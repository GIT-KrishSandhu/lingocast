from typing import Optional, Any
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = Field(default="ok", description="Service health status")
    service: str = Field(default="lingocast-ai-service", description="Service name")
    version: str = Field(default="1.0.0", description="Service version")
    environment: str = Field(..., description="Running environment")
    gemini_configured: bool = Field(..., description="Whether Gemini API key is configured")
    gemini_model: str = Field(..., description="Active Gemini model")
    active_translation_provider: str = Field(..., description="Configured translation provider")
    google_translate_configured: bool = Field(..., description="Whether Google Cloud Translation is configured")
    translation_enabled: bool = Field(..., description="Whether live translation is enabled")
    translation_metrics: Optional[dict[str, Any]] = Field(default=None, description="Cost protection metrics")
