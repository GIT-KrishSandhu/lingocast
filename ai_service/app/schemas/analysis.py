from typing import Optional, Any
from pydantic import BaseModel, Field


class SentimentAnalysisRequest(BaseModel):
    """Input payload for sentiment, tone, and readability evaluation."""
    text: str = Field(..., min_length=1, description="Message text to analyze")
    subject: Optional[str] = Field(default=None, description="Optional subject line")
    language: str = Field(default="en", description="Language code of text")
    target_tone: Optional[str] = Field(
        default=None,
        description="Desired target tone to evaluate against (e.g. informative, urgent, empathetic)"
    )


class SentimentAnalysisResponse(BaseModel):
    """Output results of sentiment, tone, and readability analysis."""
    sentiment: str = Field(..., description="Sentiment classification: POSITIVE, NEUTRAL, URGENT, CRITICAL")
    sentiment_score: float = Field(..., description="Normalized sentiment score from -1.0 to 1.0")
    detected_tone: str = Field(..., description="Dominant detected tone")
    tone_alignment_score: float = Field(default=100.0, description="How well text matches target tone (0-100)")
    reading_ease_score: float = Field(..., description="Flesch reading ease or linguistic accessibility index (0-100)")
    reading_level: str = Field(..., description="Target audience reading level: Elementary, High School, College, Advanced")
    urgency_level: str = Field(..., description="Urgency rating: LOW, MEDIUM, HIGH, CRITICAL")
    tone_improvement_suggestions: list[str] = Field(
        default_factory=list,
        description="Actionable editorial suggestions to optimize tone and accessibility"
    )
    optimized_text_preview: Optional[str] = Field(
        default=None,
        description="Optional AI-suggested revision preview with improved tone"
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


class PersonalizationRequest(BaseModel):
    """Input payload for generating audience demographic tailored content variants."""
    base_text: str = Field(..., min_length=1, description="Original source message to personalize")
    subject: Optional[str] = Field(default=None, description="Original subject line")
    campaign_type: str = Field(default="AWARENESS", description="Campaign category")
    language: str = Field(default="en", description="Language code")
    target_demographics: dict[str, Any] = Field(
        default_factory=dict,
        description="Audience segment attributes (age_group, occupation, region, education, literacy)",
        examples=[{"age_group": "young_adults", "region": "urban", "literacy": "fluent"}]
    )
    tone_preference: Optional[str] = Field(
        default="accessible",
        description="Preferred communication tone for this audience demographic"
    )


class PersonalizationResponse(BaseModel):
    """Output payload of audience-specific personalized message."""
    personalized_subject: Optional[str] = Field(default=None)
    personalized_body: str = Field(..., description="Adapted message text tailored to audience demographic")
    demographic_adaptations_made: list[str] = Field(
        default_factory=list,
        description="Summary of stylistic and cultural adaptations applied"
    )
    model: str = Field(default="gemini-3.8-flash")
    metadata: dict[str, Any] = Field(default_factory=dict)

