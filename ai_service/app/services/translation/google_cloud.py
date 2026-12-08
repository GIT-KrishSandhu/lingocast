import html
import logging
import os
import re
import time
from typing import Any, List, Optional, Tuple
from app.config import settings
from app.schemas.translation import TranslationRequest, TranslationResponse
from app.services.translation.base import TranslationProviderInterface
from app.services.translation.catalog import (
    SUPPORTED_LANGUAGES,
    validate_language_pair,
)
from app.services.translation.cache import translation_cache
from app.services.translation.deduplication import deduplicator
from app.services.translation.cost_guard import (
    cost_guard,
    CostProtectionError,
)

logger = logging.getLogger("lingocast.ai_service.google_cloud")

PLACEHOLDER_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")
SPAN_RESTORE_PATTERN = re.compile(
    r'<span[^>]*translate=["\']?no["\']?[^>]*>(.*?)</span>',
    re.IGNORECASE | re.DOTALL,
)


def protect_placeholders(text: str) -> Tuple[str, str, List[str]]:
    """
    Protect whitelisted {{ placeholder }} tokens from being translated by Google NMT.
    Returns (prepared_text, mime_type, original_tokens).
    If no placeholders are present, returns raw text with text/plain unchanged.
    """
    if not text or not PLACEHOLDER_PATTERN.search(text):
        return text, "text/plain", []

    tokens: List[str] = []
    parts: List[str] = []
    last_idx = 0
    for match in PLACEHOLDER_PATTERN.finditer(text):
        parts.append(html.escape(text[last_idx : match.start()], quote=False))
        canonical = f"{{{{ {match.group(1)} }}}}"
        tokens.append(canonical)
        parts.append(f'<span translate="no">{canonical}</span>')
        last_idx = match.end()
    parts.append(html.escape(text[last_idx:], quote=False))
    return "".join(parts), "text/html", tokens


def restore_placeholders(translated_text: str, expected_tokens: List[str]) -> str:
    """
    Restore protected <span translate="no">{{ token }}</span> blocks back to plain
    {{ token }} placeholders and unescape HTML entities.
    """
    if not expected_tokens:
        return translated_text

    unwrapped = SPAN_RESTORE_PATTERN.sub(lambda m: m.group(1), translated_text)
    restored = html.unescape(unwrapped)

    # Normalize spacing inside restored placeholders back to canonical {{ token }}
    restored = PLACEHOLDER_PATTERN.sub(lambda m: f"{{{{ {m.group(1)} }}}}", restored)
    return restored


class GoogleCloudTranslationConfigurationError(Exception):
    """Raised when Google Cloud Translation is selected but required credentials or project are missing."""
    pass


class GoogleCloudTranslationProviderError(Exception):
    """Raised when Google Cloud Translation API returns a failure."""
    def __init__(self, message: str, status_code: int = 502, error_type: str = "PROVIDER_ERROR"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


class GoogleCloudTranslationProvider(TranslationProviderInterface):
    """
    Official Google Cloud Translation (Neural Machine Translation / NMT) provider.
    Conforms to TranslationProviderInterface.
    Equipped with rigorous cost protection:
    - Translation caching (avoids repeated API calls for identical source text)
    - In-flight request deduplication
    - Accurate character accounting (including whitespace)
    - Daily and monthly budget limits enforcement
    - Bounded exponential retries on transient network/rate errors only
    """

    def __init__(
        self,
        project_id: Optional[str] = None,
        location: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        client_override: Optional[Any] = None,
    ):
        self.project_id = project_id or settings.GOOGLE_CLOUD_PROJECT_ID
        self.location = location or settings.GOOGLE_CLOUD_TRANSLATION_LOCATION
        self.model = model or settings.GOOGLE_CLOUD_TRANSLATION_MODEL
        self.timeout_seconds = timeout_seconds or settings.GOOGLE_CLOUD_TRANSLATION_TIMEOUT_SECONDS
        self._client = client_override

    @property
    def provider_name(self) -> str:
        return "google_cloud"

    def get_supported_languages(self) -> list[str]:
        return list(SUPPORTED_LANGUAGES.keys())

    def validate_language_pair(self, source_lang: str, target_lang: str) -> tuple[bool, Optional[str]]:
        return validate_language_pair(source_lang, target_lang)

    @property
    def is_configured(self) -> bool:
        """Check whether Google Cloud project ID is configured."""
        if not self.project_id:
            return False
        clean_project = self.project_id.strip()
        return len(clean_project) >= 3 and clean_project not in ("placeholder", "your-gcp-project-id")

    def _get_client(self):
        """Lazy-initialize Google Cloud Translation client."""
        if self._client is not None:
            return self._client

        if not self.is_configured:
            raise GoogleCloudTranslationConfigurationError(
                "Google Cloud Translation is not configured. Set GOOGLE_CLOUD_PROJECT_ID "
                "and GOOGLE_APPLICATION_CREDENTIALS environment variables."
            )

        # Fallback to host credentials path if running outside Docker container and container path does not exist
        current_creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") or settings.GOOGLE_APPLICATION_CREDENTIALS
        if current_creds and not os.path.exists(current_creds):
            if settings.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH and os.path.exists(settings.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH):
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH
        elif not current_creds and settings.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH:
            if os.path.exists(settings.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH):
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH

        try:
            from google.cloud import translate_v3 as translate
            self._client = translate.TranslationServiceClient()
            return self._client
        except Exception as exc:
            raise GoogleCloudTranslationConfigurationError(
                f"Failed to initialize Google Cloud Translation client: {str(exc)}"
            )

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        """
        Translate request using Google Cloud NMT with layered cost safeguards.
        1. Validates language pair against the 12-language catalog.
        2. Checks cache (returns immediately if hit, $0 cost).
        3. Checks cost guard limits (enforcing daily, monthly, and per-request caps).
        4. In-flight deduplication (prevents concurrent duplicate billable requests).
        5. Executes API call with bounded exponential retries.
        6. Updates usage counters and cache.
        """
        # Step 1: Validate language pair
        is_valid, error = self.validate_language_pair(request.source_language, request.target_language)
        if not is_valid:
            raise ValueError(error)

        # Step 2: Check cache
        cached_result = translation_cache.get(
            text=request.text,
            source_lang=request.source_language,
            target_lang=request.target_language,
            provider=self.provider_name,
            model=self.model,
        )
        if cached_result:
            logger.info(
                "Cache HIT for [%s -> %s] (%d chars). Bypassing billable API call.",
                request.source_language,
                request.target_language,
                len(request.text),
            )
            return cached_result

        # Step 3: Check Cost Guard limits
        # Raises TranslationDisabledError, DailyLimitExceededError, etc. if thresholds violated
        billable_chars = cost_guard.check_request(request.text, target_languages_count=1)

        # Step 4: In-flight deduplication key
        dedup_key = translation_cache.generate_cache_key(
            text=request.text,
            source_lang=request.source_language,
            target_lang=request.target_language,
            provider=self.provider_name,
            model=self.model,
        )

        async def _execute_remote_translation() -> TranslationResponse:
            return await self._call_google_api(request, billable_chars)

        return await deduplicator.execute_or_wait(dedup_key, _execute_remote_translation)

    async def _call_google_api(self, request: TranslationRequest, billable_chars: int) -> TranslationResponse:
        """Call Google Cloud Translation API with bounded retries and latency tracking."""
        client = self._get_client()
        parent = f"projects/{self.project_id}/locations/{self.location}"

        start_time = time.monotonic()
        last_error = None
        max_retries = 3

        prepared_text, mime_type, expected_tokens = protect_placeholders(request.text)

        for attempt in range(1, max_retries + 1):
            try:
                # Prepare Google Cloud Translation request
                # Standard NMT model
                api_request = {
                    "parent": parent,
                    "contents": [prepared_text],
                    "mime_type": mime_type,
                    "source_language_code": request.source_language,
                    "target_language_code": request.target_language,
                }

                # If a custom model path is specified
                if self.model and self.model != "nmt":
                    api_request["model"] = f"{parent}/models/{self.model}"

                # Execute synchronous gRPC call
                response = client.translate_text(
                    request=api_request,
                    timeout=self.timeout_seconds,
                )

                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                if not response.translations:
                    raise GoogleCloudTranslationProviderError("Empty response from Google Cloud Translation API")

                translated_text = restore_placeholders(
                    response.translations[0].translated_text,
                    expected_tokens,
                )

                # Build response schema
                result = TranslationResponse(
                    original_text=request.text,
                    translated_text=translated_text,
                    source_language=request.source_language,
                    target_language=request.target_language,
                    provider=self.provider_name,
                    metadata={
                        "model": self.model,
                        "billable_characters": billable_chars,
                        "estimated_cost_usd": round(cost_guard.estimate_cost_usd(billable_chars), 6),
                        "latency_ms": elapsed_ms,
                        "cache_hit": False,
                    },
                )

                # Record accounting and store in cache
                cost_guard.record_usage(billable_chars)
                translation_cache.put(
                    text=request.text,
                    source_lang=request.source_language,
                    target_lang=request.target_language,
                    provider=self.provider_name,
                    response=result,
                    model=self.model,
                )

                return result

            except Exception as exc:
                last_error = exc
                err_msg = str(exc)

                # Check if transient or permanent
                is_transient = any(
                    transient_kw in err_msg.lower()
                    for transient_kw in ("429", "resource_exhausted", "503", "unavailable", "timeout", "deadline")
                )

                # Do NOT retry permanent errors (e.g. 400 Bad Request, 401 Unauthenticated, 403 Forbidden)
                if not is_transient or attempt >= max_retries:
                    break

                logger.warning(
                    "Google Translation attempt %d/%d failed with transient error: %s. Retrying...",
                    attempt,
                    max_retries,
                    err_msg,
                )
                time.sleep(0.5 * (2 ** (attempt - 1)))

        # Handle terminal error
        err_str = str(last_error) if last_error else "Unknown translation error"
        err_upper = err_str.upper()
        status_code = 502
        err_type = "PROVIDER_ERROR"

        if "429" in err_upper or "RESOURCE_EXHAUSTED" in err_upper:
            status_code = 429
            err_type = "RATE_LIMIT_EXCEEDED"
        elif any(kw in err_upper for kw in ("PERMISSION_DENIED", "PERMISSION DENIED", "UNAUTHENTICATED", "401", "403")):
            status_code = 401
            err_type = "AUTHENTICATION_FAILED"
        elif "DEADLINE_EXCEEDED" in err_upper or "TIMEOUT" in err_upper:
            status_code = 504
            err_type = "TIMEOUT"

        logger.error("Google Cloud Translation failed terminally: %s", err_str)
        raise GoogleCloudTranslationProviderError(
            message=f"Google Cloud Translation failed: {err_str}",
            status_code=status_code,
            error_type=err_type,
        )
