import os
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent


class Settings(BaseSettings):
    """Configuration settings for the LingoCast AI Service."""
    model_config = SettingsConfigDict(
        env_file=[
            os.path.join(ROOT_DIR, ".env"),
            os.path.join(BASE_DIR, ".env"),
        ],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # General
    ENVIRONMENT: str = Field(default="development", description="Environment mode (development, staging, production)")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    HOST: str = Field(default="0.0.0.0", description="Bind host")
    PORT: int = Field(default=8001, description="Bind port")

    # Internal Service Security
    INTERNAL_SERVICE_KEY: str = Field(
        default="lingocast-internal-service-secret-key-change-in-production",
        description="Shared secret for inter-service communication between Django/Celery and FastAPI",
    )

    # Google Gemini API
    GEMINI_API_KEY: Optional[str] = Field(
        default=None,
        description="Google Gemini API Key (keep secret, never commit to git)",
    )
    GEMINI_MODEL: str = Field(
        default="gemini-3.8-flash",
        description="Default Gemini model to use for generation",
    )
    GEMINI_TIMEOUT_SECONDS: int = Field(
        default=90,
        description="Timeout for Gemini API requests in seconds",
    )
    GEMINI_MAX_RETRIES: int = Field(
        default=3,
        description="Max retry attempts on transient Gemini errors",
    )
    GEMINI_FALLBACK_MODELS: str = Field(
        default="gemini-3.5-flash,gemini-3.6-flash,gemini-3.7-flash,gemini-3.8-flash,gemini-3.1-flash-lite",
        description="Comma-separated backup Gemini models tried immediately on 503/504/429/404",
    )

    def get_fallback_models(self) -> list[str]:
        return [m.strip() for m in self.GEMINI_FALLBACK_MODELS.split(",") if m.strip()]

    # Translation General Settings
    ACTIVE_TRANSLATION_PROVIDER: str = Field(
        default="mock",
        description="Active provider for translation: 'mock', 'google_cloud', or 'indictrans2'",
    )

    # Cost Protection & Usage Limits (Strict Cost Minimization)
    TRANSLATION_ENABLED: bool = Field(
        default=False,
        description="Whether live external translation is enabled. Disabled by default until owner approval.",
    )
    TRANSLATION_MAX_CHARS_PER_REQUEST: int = Field(
        default=5000,
        description="Maximum characters allowed in a single translation request (including whitespace).",
    )
    TRANSLATION_MAX_DAILY_CHARS: int = Field(
        default=50000,
        description="Maximum cumulative billable characters allowed per day across all requests.",
    )
    TRANSLATION_MAX_MONTHLY_CHARS: int = Field(
        default=500000,
        description="Maximum cumulative billable characters allowed per month (matches Google free credit threshold).",
    )
    TRANSLATION_MAX_TARGET_LANGUAGES: int = Field(
        default=12,
        description="Maximum number of target languages per translation operation.",
    )
    TRANSLATION_CACHE_TTL_SECONDS: int = Field(
        default=604800,  # 7 days
        description="Time-to-live for cached translations in seconds.",
    )
    TRANSLATION_CACHE_MAX_ENTRIES: int = Field(
        default=10000,
        description="Maximum entries stored in the translation cache.",
    )

    # Google Cloud Translation NMT Settings
    GOOGLE_CLOUD_PROJECT_ID: Optional[str] = Field(
        default=None,
        description="Google Cloud Project ID for Translation API",
    )
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = Field(
        default=None,
        description="Path to service account credentials JSON file (e.g., /app/secrets/google-translation.json inside container)",
    )
    GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH: Optional[str] = Field(
        default=None,
        description="Host path to service account credentials JSON file for Docker volume mounting or local host development",
    )
    GOOGLE_CLOUD_TRANSLATION_LOCATION: str = Field(
        default="global",
        description="Google Cloud Translation location ('global' or region)",
    )
    GOOGLE_CLOUD_TRANSLATION_MODEL: str = Field(
        default="nmt",
        description="Google Cloud Translation model ('nmt')",
    )
    GOOGLE_CLOUD_TRANSLATION_TIMEOUT_SECONDS: int = Field(
        default=15,
        description="Timeout for Google Cloud Translation API requests in seconds",
    )

    # IndicTrans2 Settings (Retained for provider independence)
    INDICTRANS2_MODEL_DIR: str = Field(
        default="/app/models/indictrans2",
        description="Directory containing IndicTrans2 model checkpoints",
    )
    INDICTRANS2_DEVICE: str = Field(
        default="cpu",
        description="Inference device: 'cpu' or 'cuda'",
    )
    INDICTRANS2_COMPUTE_TYPE: str = Field(
        default="int8",
        description="Computation quantization type: 'int8', 'float16', 'float32'",
    )

    @property
    def is_gemini_configured(self) -> bool:
        """Return True if a non-placeholder Gemini API key is configured."""
        if not self.GEMINI_API_KEY:
            return False
        clean_key = self.GEMINI_API_KEY.strip()
        if clean_key in ("", "your_api_key_here", "placeholder", "None"):
            return False
        return len(clean_key) >= 10

    @property
    def is_google_translate_configured(self) -> bool:
        """Return True if Google Cloud project ID and credentials path are set."""
        if not self.GOOGLE_CLOUD_PROJECT_ID:
            return False
        clean_project = self.GOOGLE_CLOUD_PROJECT_ID.strip()
        if clean_project in ("", "placeholder", "your-gcp-project-id"):
            return False
        return bool(
            self.GOOGLE_APPLICATION_CREDENTIALS
            or self.GOOGLE_APPLICATION_CREDENTIALS_HOST_PATH
            or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        )


settings = Settings()
