"""
LingoCast Automated Content Quality and Compliance Validation Engine
Performs multi-criteria inspection:
1. Channel constraint enforcement (character limits, format constraints).
2. Public safety and crisis verification (emergency helpline checks).
3. Non-partisan civic communication standards (neutral tone, zero discriminatory/unverified claims).
4. Readability and plain language accessibility score.
5. Produces explainable AI recommendations distinct from human approval.
"""

import re
from typing import Optional, Any
from app.schemas.compliance import ComplianceValidationRequest, ComplianceValidationResponse
from app.services.sentiment_engine import calculate_reading_ease


CHANNEL_LIMITS = {
    "SMS": 160,
    "PUSH": 120,
    "WHATSAPP": 1024,
    "EMAIL": 5000,
    "WEB": 10000,
}


class ComplianceEngine:
    """Validates public campaign communication content against civic and technical rules."""

    @classmethod
    def validate_content(cls, request: ComplianceValidationRequest) -> ComplianceValidationResponse:
        violations = []
        suggestions = []
        deductions = 0.0

        char_count = len(request.text)
        channel = (request.channel_type or "EMAIL").upper()
        max_allowed = CHANNEL_LIMITS.get(channel, 5000)

        # 1. Channel Constraint Check
        channel_status = "PASSED"
        if char_count > max_allowed:
            channel_status = "FAILED"
            violations.append(
                f"Channel limit exceeded: {channel} allows maximum {max_allowed} characters; text contains {char_count} characters."
            )
            suggestions.append(f"Trim {char_count - max_allowed} characters to satisfy {channel} delivery restrictions.")
            deductions += 30.0

        channel_check = {
            "channel": channel,
            "character_count": char_count,
            "max_allowed": max_allowed,
            "status": channel_status
        }

        # 2. Content Safety & Non-Partisan Check
        safety_status = "PASSED"
        prohibited_terms = ['vote for', 'political party', 'boycott', 'guaranteed cure', 'secret remedy']
        text_lower = request.text.lower()
        found_prohibited = [t for t in prohibited_terms if t in text_lower]

        if found_prohibited:
            safety_status = "FAILED"
            violations.append(f"Content contains non-compliant or partisan terms: {', '.join(found_prohibited)}")
            suggestions.append("Ensure communication strictly maintains neutral, non-partisan public service tone.")
            deductions += 40.0

        safety_check = {
            "safety_verdict": safety_status,
            "flagged_keywords": found_prohibited,
        }

        # 3. Civic Guidelines & Emergency Protocols
        civic_status = "PASSED"
        campaign_type = (request.campaign_type or "AWARENESS").upper()

        if campaign_type == "EMERGENCY":
            helpline_keywords = ['1075', '112', '108', '100', '101', '102', 'helpline', 'emergency number', 'toll-free']
            has_helpline = any(hk in text_lower for hk in helpline_keywords)
            if not has_helpline:
                civic_status = "FLAGGED"
                violations.append("Emergency Alert is missing an official emergency response helpline or phone number.")
                suggestions.append("Add official helpline (e.g., 'Emergency response: Call 112 / 1075') for public assistance.")
                deductions += 20.0

        civic_check = {
            "campaign_type": campaign_type,
            "guideline_verdict": civic_status,
            "has_official_attribution": bool(request.subject or "government" in text_lower or "official" in text_lower or "public" in text_lower)
        }

        # 4. Readability Score
        readability, reading_level, _, _ = calculate_reading_ease(request.text, request.language)
        if readability < 40.0:
            suggestions.append("Text complexity is high. Use shorter words and plain phrasing to improve accessibility.")
            deductions += 10.0

        overall_quality = max(0.0, min(100.0, round(100.0 - deductions, 1)))

        # 5. Overall Verdict & AI Recommendation
        if violations and any("FAILED" in v for v in [channel_status, safety_status]):
            compliance_status = "FAILED"
            recommendation = "DO_NOT_PUBLISH"
        elif violations or civic_status == "FLAGGED" or overall_quality < 75.0:
            compliance_status = "FLAGGED"
            recommendation = "REVISION_RECOMMENDED"
        else:
            compliance_status = "PASSED"
            recommendation = "RECOMMEND_APPROVAL"

        return ComplianceValidationResponse(
            compliance_status=compliance_status,
            overall_quality_score=overall_quality,
            readability_score=readability,
            channel_constraint_check=channel_check,
            content_safety_check=safety_check,
            civic_guidelines_check=civic_check,
            rule_violations=violations,
            suggested_revisions=suggestions,
            ai_recommendation=recommendation,
            metadata={"reading_level": reading_level, "channel": channel}
        )

