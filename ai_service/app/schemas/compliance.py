from typing import Optional, Any
from pydantic import BaseModel, Field


class ComplianceValidationRequest(BaseModel):
    """Input payload for automated content quality and compliance validation."""
    text: str = Field(..., min_length=1, description="Message text to inspect")
    subject: Optional[str] = Field(default=None, description="Optional subject line")
    campaign_type: str = Field(default="AWARENESS", description="Campaign category (AWARENESS, EMERGENCY, etc.)")
    language: str = Field(default="en", description="Language code")
    channel_type: Optional[str] = Field(default="EMAIL", description="Target communication channel")


class ComplianceValidationResponse(BaseModel):
    """Output results of automated content quality and compliance inspection."""
    compliance_status: str = Field(
        ...,
        description="Overall compliance verdict: PASSED, FLAGGED, FAILED"
    )
    overall_quality_score: float = Field(
        ...,
        description="Composite quality score from 0.0 to 100.0"
    )
    readability_score: float = Field(
        ...,
        description="Text clarity score from 0.0 to 100.0"
    )
    channel_constraint_check: dict[str, Any] = Field(
        default_factory=dict,
        description="Length limits and formatting compliance per channel"
    )
    content_safety_check: dict[str, Any] = Field(
        default_factory=dict,
        description="Evaluation against hate speech, misinformation, and sensitive content"
    )
    civic_guidelines_check: dict[str, Any] = Field(
        default_factory=dict,
        description="Evaluation against public administration and neutral non-partisan standards"
    )
    rule_violations: list[str] = Field(
        default_factory=list,
        description="Specific policy guidelines or constraints violated"
    )
    suggested_revisions: list[str] = Field(
        default_factory=list,
        description="Specific recommendations to achieve 100% compliance"
    )
    ai_recommendation: str = Field(
        ...,
        description="AI advisory verdict: RECOMMEND_APPROVAL, REVISION_RECOMMENDED, DO_NOT_PUBLISH"
    )
    metadata: dict[str, Any] = Field(default_factory=dict)

