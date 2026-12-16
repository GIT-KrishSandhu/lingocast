import asyncio
import json
import logging
import time
from typing import Optional, Any
from app.config import settings
from app.schemas.generation import ContentGenerationRequest, ContentGenerationResponse
from app.services.prompt_templates import PromptTemplateEngine

logger = logging.getLogger("lingocast.ai_service.gemini")


class GeminiConfigurationError(Exception):
    """Raised when Gemini API is requested but credentials are missing or invalid."""
    pass


class GeminiProviderError(Exception):
    """Raised when the Gemini API encounters a provider, quota, or network failure."""
    def __init__(self, message: str, status_code: int = 502, error_type: str = "PROVIDER_ERROR"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


class GeminiClient:
    """
    Official Google Gemini API client for campaign communication content generation.
    Supports gemini-3.8-flash, structured prompt construction, bounded retries,
    timeout handling, and graceful missing-credential behavior.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        max_retries: Optional[int] = None,
    ):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self.timeout_seconds = timeout_seconds or settings.GEMINI_TIMEOUT_SECONDS
        self.max_retries = max_retries or settings.GEMINI_MAX_RETRIES

    @property
    def is_configured(self) -> bool:
        """Check if a non-empty, non-placeholder API key is available."""
        if not self.api_key:
            return False
        clean_key = self.api_key.strip()
        return len(clean_key) >= 10 and clean_key not in ("your_api_key_here", "placeholder")

    def _build_system_instruction(self) -> str:
        """Build specialized system instructions for public communication campaigns."""
        return PromptTemplateEngine.build_system_instruction()

    def _build_prompt(self, request: ContentGenerationRequest) -> str:
        """Construct a structured prompt guiding the model to produce both subject and body."""
        return PromptTemplateEngine.build_prompt(request)

    async def generate_content(
        self,
        request: ContentGenerationRequest,
        mock_response: Optional[dict[str, Any]] = None,
    ) -> ContentGenerationResponse:
        """
        Generate campaign communication content using Google Gemini API.
        If mock_response is supplied (in unit tests), uses it without making network calls.
        """
        # If in unit test mock mode
        if mock_response is not None:
            return ContentGenerationResponse(
                subject=mock_response.get("subject"),
                body=mock_response.get("body", "Mock message body"),
                output_language=request.requested_language,
                requested_content_type=request.requested_content_type,
                channel_type=request.channel_type,
                model=self.model,
                metadata={
                    "is_mock": True,
                    "prompt_tokens": 120,
                    "candidates_tokens": 85,
                    "total_tokens": 205,
                    "latency_ms": 15,
                },
            )

        # Validate credential presence
        if not self.is_configured:
            raise GeminiConfigurationError(
                "Gemini API key is not configured. Please set the GEMINI_API_KEY environment variable."
            )

        # Real Google GenAI SDK call
        start_time = time.monotonic()
        prompt = self._build_prompt(request)
        system_instruction = self._build_system_instruction()

        # Import google-genai client dynamically to isolate dependencies
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise GeminiProviderError(
                f"google-genai SDK is not installed: {str(exc)}",
                status_code=500,
                error_type="SDK_MISSING",
            )

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=int(self.timeout_seconds * 1000)),
        )

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.7,
                    max_output_tokens=request.max_tokens,
                    response_mime_type="application/json",
                )

                response = await asyncio.to_thread(
                    client.models.generate_content,
                    model=self.model,
                    contents=prompt,
                    config=config,
                )

                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                raw_text = response.text or "{}"
                try:
                    parsed = json.loads(raw_text)
                    subject = parsed.get("subject")
                    body = parsed.get("body", raw_text)
                except json.JSONDecodeError:
                    subject = request.campaign_title
                    body = raw_text

                return ContentGenerationResponse(
                    subject=subject,
                    body=body,
                    output_language=request.requested_language,
                    requested_content_type=request.requested_content_type,
                    channel_type=request.channel_type,
                    model=self.model,
                    metadata={
                        "is_mock": False,
                        "latency_ms": elapsed_ms,
                        "finish_reason": "STOP",
                    },
                )

            except Exception as exc:
                last_error = exc
                err_str = str(exc)
                logger.warning("Gemini API attempt %d/%d failed: %s", attempt, self.max_retries, err_str)
                non_retryable = any(
                    token in err_str
                    for token in (
                        "RESOURCE_EXHAUSTED",
                        "429",
                        "401",
                        "UNAUTHENTICATED",
                        "PERMISSION_DENIED",
                        "API_KEY_INVALID",
                        "API key not valid",
                        "ACCESS_TOKEN_TYPE_UNSUPPORTED",
                    )
                )
                if attempt < self.max_retries and not non_retryable:
                    # Non-blocking exponential backoff for transient errors only
                    await asyncio.sleep(0.5 * (2 ** (attempt - 1)))
                else:
                    break

        # Map error
        err_msg = str(last_error) if last_error else "Unknown Gemini API error"
        status_code = 502
        if "RESOURCE_EXHAUSTED" in err_msg or "429" in err_msg:
            status_code = 429
            err_type = "QUOTA_EXCEEDED"
        elif any(
            token in err_msg
            for token in ("PERMISSION_DENIED", "API_KEY_INVALID", "401", "UNAUTHENTICATED", "API key not valid")
        ):
            status_code = 401
            err_type = "INVALID_CREDENTIALS"
        else:
            err_type = "PROVIDER_ERROR"

        raise GeminiProviderError(
            message=f"Gemini generation failed: {err_msg}",
            status_code=status_code,
            error_type=err_type,
        )

