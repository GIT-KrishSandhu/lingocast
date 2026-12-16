import logging
import requests
from typing import Any
from django.conf import settings

logger = logging.getLogger("lingocast.apps.ai.services")


class AIClientException(Exception):
    """Base exception for AI microservice communication."""
    def __init__(self, message: str, status_code: int = 500, error_code: str = "AI_SERVICE_ERROR"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class AITransientError(AIClientException):
    """Transient network, rate limit, or timeout error eligible for bounded retry."""
    pass


class AIPermanentError(AIClientException):
    """Permanent client, validation, or authentication error that must NOT be retried."""
    pass


class AIServiceClient:
    """
    HTTP client for inter-service communication from Celery/Django to FastAPI AI Service.
    Secured by X-Internal-Service-Key.
    Implements timeout boundaries and error classification.
    """

    def __init__(self, base_url: str = None, service_key: str = None, timeout: int = 30):
        self.base_url = (base_url or getattr(settings, 'AI_SERVICE_URL', 'http://localhost:8001')).rstrip('/')
        self.service_key = service_key or getattr(
            settings,
            'INTERNAL_SERVICE_KEY',
            'lingocast-internal-service-secret-key-change-in-production'
        )
        self.timeout = timeout

    def _get_headers(self) -> dict[str, str]:
        return {
            'X-Internal-Service-Key': self.service_key,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }

    def _handle_response(self, response: requests.Response) -> dict[str, Any]:
        """Parse response and classify errors into transient or permanent."""
        if response.ok:
            return response.json()

        status_code = response.status_code
        try:
            error_json = response.json()
            error_detail = error_json.get('detail', {})
            if isinstance(error_detail, dict):
                error_msg = error_detail.get('message', str(error_detail))
                error_code = error_detail.get('code', 'AI_SERVICE_ERROR')
            else:
                error_msg = str(error_detail)
                error_code = 'AI_SERVICE_ERROR'
        except Exception:
            error_msg = response.text or f"HTTP {status_code} error from AI service"
            error_code = f"HTTP_{status_code}"

        # Quota exhaustion (429) should fail fast without burning Celery retries
        if status_code == 429:
            raise AIPermanentError(
                message=f"AI service quota/rate limit reached (429): {error_msg}",
                status_code=status_code,
                error_code=error_code,
            )

        # Classify transient errors (eligible for bounded Celery retry)
        if status_code in (502, 503, 504):
            raise AITransientError(
                message=f"Transient AI service error ({status_code}): {error_msg}",
                status_code=status_code,
                error_code=error_code,
            )

        # Permanent errors (do NOT retry)
        raise AIPermanentError(
            message=f"Permanent AI service error ({status_code}): {error_msg}",
            status_code=status_code,
            error_code=error_code,
        )

    def generate_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch campaign content generation request to FastAPI service."""
        url = f"{self.base_url}/api/v1/generate/content"
        try:
            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=self.timeout
            )
            return self._handle_response(response)
        except requests.exceptions.Timeout as exc:
            logger.warning("AI generation request timed out after %ds", self.timeout)
            raise AITransientError("AI generation request timed out.", status_code=504, error_code="TIMEOUT")
        except requests.exceptions.ConnectionError as exc:
            logger.warning("Failed to connect to AI service at %s", self.base_url)
            raise AITransientError(
                f"Could not connect to AI microservice at {self.base_url}.",
                status_code=503,
                error_code="CONNECTION_FAILED"
            )
        except AIClientException:
            raise
        except Exception as exc:
            logger.exception("Unexpected error communicating with AI service: %s", str(exc))
            raise AIPermanentError(f"Unexpected AI communication failure: {str(exc)}")

    def translate_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch translation request to FastAPI service."""
        url = f"{self.base_url}/api/v1/translate"
        try:
            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=self.timeout
            )
            return self._handle_response(response)
        except requests.exceptions.Timeout as exc:
            logger.warning("AI translation request timed out after %ds", self.timeout)
            raise AITransientError("AI translation request timed out.", status_code=504, error_code="TIMEOUT")
        except requests.exceptions.ConnectionError as exc:
            logger.warning("Failed to connect to AI service for translation at %s", self.base_url)
            raise AITransientError(
                f"Could not connect to AI microservice at {self.base_url}.",
                status_code=503,
                error_code="CONNECTION_FAILED"
            )
        except AIClientException:
            raise
        except Exception as exc:
            logger.exception("Unexpected error translating content: %s", str(exc))
            raise AIPermanentError(f"Unexpected translation communication failure: {str(exc)}")

    def analyze_sentiment(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch sentiment and tone analysis request to FastAPI service."""
        url = f"{self.base_url}/api/v1/analyze/sentiment-tone"
        try:
            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=self.timeout
            )
            return self._handle_response(response)
        except requests.exceptions.Timeout:
            raise AITransientError("AI sentiment analysis timed out.", status_code=504, error_code="TIMEOUT")
        except requests.exceptions.ConnectionError:
            raise AITransientError(f"Could not connect to AI microservice at {self.base_url}.", status_code=503, error_code="CONNECTION_FAILED")
        except AIClientException:
            raise
        except Exception as exc:
            raise AIPermanentError(f"Sentiment analysis failure: {str(exc)}")

    def personalize_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch demographic personalization request to FastAPI service."""
        url = f"{self.base_url}/api/v1/generate/personalized"
        try:
            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=self.timeout
            )
            return self._handle_response(response)
        except requests.exceptions.Timeout:
            raise AITransientError("AI personalization request timed out.", status_code=504, error_code="TIMEOUT")
        except requests.exceptions.ConnectionError:
            raise AITransientError(f"Could not connect to AI microservice at {self.base_url}.", status_code=503, error_code="CONNECTION_FAILED")
        except AIClientException:
            raise
        except Exception as exc:
            raise AIPermanentError(f"Personalization failure: {str(exc)}")

    def validate_compliance(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch quality and compliance validation request to FastAPI service."""
        url = f"{self.base_url}/api/v1/validate/compliance"
        try:
            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=self.timeout
            )
            return self._handle_response(response)
        except requests.exceptions.Timeout:
            raise AITransientError("AI compliance validation timed out.", status_code=504, error_code="TIMEOUT")
        except requests.exceptions.ConnectionError:
            raise AITransientError(f"Could not connect to AI microservice at {self.base_url}.", status_code=503, error_code="CONNECTION_FAILED")
        except AIClientException:
            raise
        except Exception as exc:
            raise AIPermanentError(f"Compliance validation failure: {str(exc)}")


