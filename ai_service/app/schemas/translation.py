from typing import Optional, Any
from pydantic import BaseModel, Field


class TranslationRequest(BaseModel):
    """Provider-independent translation request schema."""
    text: str = Field(
        ...,
        min_length=1,
        description="Source text to be translated",
    )
    source_language: str = Field(
        ...,
        description="Source application language code (e.g. 'en')",
        examples=["en"],
    )
    target_language: str = Field(
        ...,
        description="Target application language code (e.g. 'hi')",
        examples=["hi"],
    )
    domain: Optional[str] = Field(
        default="public_awareness",
        description="Domain context: public_awareness, healthcare, emergency, government",
    )


class TranslationResponse(BaseModel):
    """Provider-independent translation response schema."""
    original_text: str = Field(
        ...,
        description="The source text that was translated",
    )
    translated_text: str = Field(
        ...,
        description="The resulting translated text",
    )
    source_language: str = Field(
        ...,
        description="Source application language code",
    )
    target_language: str = Field(
        ...,
        description="Target application language code",
    )
    provider: str = Field(
        ...,
        description="Identifier of the translation provider used (e.g. 'indictrans2', 'mock', 'google_cloud')",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional execution metadata (mapping codes used, latency, dry-run flag)",
    )

