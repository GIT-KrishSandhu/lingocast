from typing import Optional, Any
from pydantic import BaseModel, Field


class ContentGenerationRequest(BaseModel):
    """Input payload for generating campaign communication content."""
    campaign_title: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Title of the campaign",
        examples=["Pulse Polio National Immunization Day 2026"],
    )
    campaign_description: Optional[str] = Field(
        default=None,
        description="Detailed context and background of the campaign",
        examples=["Nationwide polio immunization drive targeting all children aged 0 to 5."],
    )
    campaign_objectives: Optional[str] = Field(
        default=None,
        description="Core behavioral or informational objectives of the campaign",
        examples=["Ensure 100% booth coverage and inform parents about nearest healthcare centers."],
    )
    campaign_type: str = Field(
        default="AWARENESS",
        description="Type/category of campaign: AWARENESS, EMERGENCY, EDUCATIONAL, ORGANIZATIONAL",
        examples=["AWARENESS"],
    )
    requested_content_type: str = Field(
        default="ANNOUNCEMENT",
        description="Format of content: ANNOUNCEMENT, ALERT, UPDATE, INVITATION, REMINDER",
        examples=["ANNOUNCEMENT"],
    )
    requested_language: str = Field(
        default="en",
        description="Target output language application code (e.g., en, hi, bn, ta)",
        examples=["en"],
    )
    channel_type: Optional[str] = Field(
        default="EMAIL",
        description="Target communication channel: EMAIL, SMS, WHATSAPP, PUSH, WEB",
        examples=["EMAIL"],
    )
    tone: Optional[str] = Field(
        default="informative",
        description="Communication tone: informative, urgent, empathetic, formal, accessible",
        examples=["informative"],
    )
    length_format: Optional[str] = Field(
        default="medium",
        description="Desired length format: short (SMS/alert), medium (standard), long (detailed circular)",
        examples=["medium"],
    )
    is_regeneration: bool = Field(
        default=False,
        description="Flag indicating whether this is a regeneration of existing content",
    )
    regeneration_instruction: Optional[str] = Field(
        default=None,
        description="Optional specific feedback or revision directive when regenerating",
        examples=["Make it more concise and emphasize helpline number 1075"],
    )
    target_languages: list[str] = Field(
        default_factory=lambda: ["en"],
        description="List of target language codes to generate or translate into",
        examples=[["en", "hi", "ta"]],
    )
    max_tokens: Optional[int] = Field(
        default=1024,
        ge=64,
        le=4096,
        description="Maximum tokens to generate",
    )


class ContentGenerationResponse(BaseModel):
    """Output payload from content generation."""
    subject: Optional[str] = Field(
        default=None,
        description="Generated subject line or headline (where applicable)",
    )
    body: str = Field(
        ...,
        description="Generated main message body",
    )
    output_language: str = Field(
        ...,
        description="Language code of generated output",
    )
    requested_content_type: str = Field(
        ...,
        description="Content type format requested",
    )
    channel_type: Optional[str] = Field(
        default=None,
        description="Communication channel for which content was formatted",
    )
    model: str = Field(
        ...,
        description="Model identifier that produced the content",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Execution metadata (token counts, finish reason, simulated flag, latency)",
    )

