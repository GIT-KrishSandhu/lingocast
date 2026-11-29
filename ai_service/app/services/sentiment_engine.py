"""
LingoCast Sentiment and Tone Analysis Engine
Evaluates message sentiment, tone alignment, linguistic reading ease, and produces actionable tone improvement recommendations.
"""

import re
import math
from typing import Optional, Any
from app.schemas.analysis import SentimentAnalysisRequest, SentimentAnalysisResponse, PersonalizationRequest, PersonalizationResponse


def calculate_reading_ease(text: str, language: str = "en") -> tuple[float, str, str, str]:
    """
    Calculate linguistic reading ease score, reading level, methodology, and language caveat.
    Clearly distinguishes English-calibrated Flesch Reading Ease from Indic language accessibility metrics.
    """
    # Sentence splitting supporting English (.!?), Indic danda (।), and Urdu/Arabic (۔؟)
    sentences = max(1, len(re.split(r'[.!?।॥۔؟\n]+', text.strip())))

    if language == "en":
        words = re.findall(r'\b[A-Za-z]+\b', text)
        word_count = max(1, len(words))
        syllable_count = 0
        for word in words:
            w = word.lower()
            count = len(re.findall(r'[aeiouy]+', w))
            if w.endswith('e') and not w.endswith('le') and count > 1:
                count -= 1
            syllable_count += max(1, count)

        # Standard Flesch Reading Ease Formula (English calibrated)
        score = 206.835 - 1.015 * (word_count / sentences) - 84.6 * (syllable_count / word_count)
        score = max(0.0, min(100.0, round(score, 1)))
        method = "flesch_reading_ease_english"
        caveat = "Standard Flesch Reading Ease formula calibrated for English syntax and syllable structures."
    else:
        # Non-English / Indic Languages: Flesch is not linguistically valid for Indic scripts
        words = re.findall(r'\b\w+\b', text, re.UNICODE)
        word_count = max(1, len(words))
        avg_sentence_len = word_count / sentences
        # Accessibility index based on Average Sentence Length (ASL)
        # Sentences under 15 words are highly accessible (80+); over 30 words are complex (<40)
        score = max(0.0, min(100.0, round(110.0 - (avg_sentence_len * 2.5), 1)))
        method = "indic_accessibility_index"
        caveat = f"Flesch formula is English-specific. For language '{language}', readability is evaluated using the Indic Sentence-Length Accessibility Index."

    if score >= 80:
        level = "Elementary"
    elif score >= 60:
        level = "High School"
    elif score >= 40:
        level = "College"
    else:
        level = "Advanced"

    return score, level, method, caveat


class SentimentEngine:
    """Evaluates tone, sentiment, and demographic personalization."""

    @classmethod
    def analyze_sentiment_and_tone(cls, request: SentimentAnalysisRequest) -> SentimentAnalysisResponse:
        text = request.text.lower()
        score, reading_level, method, caveat = calculate_reading_ease(request.text, request.language)

        # Detect Urgency
        urgent_keywords = ['immediate', 'emergency', 'urgent', 'warning', 'danger', 'alert', 'critical', 'evacuate', 'flood', 'hazard']
        urgency_matches = sum(1 for kw in urgent_keywords if kw in text)

        if urgency_matches >= 2:
            urgency = "CRITICAL"
            sentiment = "CRITICAL"
            detected_tone = "urgent"
            sentiment_score = -0.4
        elif urgency_matches == 1:
            urgency = "HIGH"
            sentiment = "URGENT"
            detected_tone = "urgent"
            sentiment_score = 0.0
        else:
            urgency = "LOW"
            # Positive / Civic Keywords
            positive_keywords = ['health', 'protect', 'welfare', 'benefit', 'safe', 'support', 'opportunity', 'scholarship', 'education', 'success']
            pos_matches = sum(1 for kw in positive_keywords if kw in text)
            if pos_matches >= 2:
                sentiment = "POSITIVE"
                detected_tone = "empathetic" if "support" in text or "care" in text else "informative"
                sentiment_score = 0.6
            else:
                sentiment = "NEUTRAL"
                detected_tone = "formal" if "hereby" in text or "notification" in text or "circular" in text else "informative"
                sentiment_score = 0.1

        suggestions = []
        if score < 50:
            suggestions.append("Simplify sentence structures to improve citizen accessibility across rural and semi-literate demographics.")
        if urgency == "CRITICAL" and not any(kw in text for kw in ['helpline', 'contact', 'call', 'toll-free', 'number']):
            suggestions.append("Critical emergency message is missing an official emergency helpline or response contact number.")
        if len(request.text.split()) > 150 and request.language == "en":
            suggestions.append("Consider breaking the text into concise bullet points for easier mobile reading.")
        if request.language != "en":
            suggestions.append(f"Language Note: Readability for '{request.language}' is evaluated using sentence-length index. English Flesch formulas do not apply directly to Indic syntax.")

        if not suggestions:
            suggestions.append("Message tone is well-calibrated and clearly communicates the public interest objective.")

        # Tone alignment
        alignment = 100.0
        if request.target_tone:
            target = request.target_tone.lower()
            if target != detected_tone:
                alignment = 75.0
                suggestions.append(f"Target tone is '{target}', but detected tone is '{detected_tone}'. Adjust vocabulary to reinforce {target} tone.")

        # Preview optimization
        optimized = request.text
        if "helpline" not in text and urgency in ("HIGH", "CRITICAL"):
            optimized = f"{request.text.strip()}\n\nOfficial Helpline: Call toll-free 1075 for immediate assistance."

        return SentimentAnalysisResponse(
            sentiment=sentiment,
            sentiment_score=sentiment_score,
            detected_tone=detected_tone,
            tone_alignment_score=alignment,
            reading_ease_score=score,
            reading_level=reading_level,
            urgency_level=urgency,
            tone_improvement_suggestions=suggestions,
            optimized_text_preview=optimized if optimized != request.text else None,
            metadata={
                "word_count": len(request.text.split()),
                "analyzed_language": request.language,
                "reading_ease_method": method,
                "reading_ease_limitation": caveat,
            }
        )

    @classmethod
    def personalize_content(cls, request: PersonalizationRequest) -> PersonalizationResponse:
        """Adapt a base message for an approved demographic profile (rural, urban_youth, elderly)."""
        demographics = request.target_demographics or {}
        profile = str(demographics.get("profile", "")).lower()
        age_group = str(demographics.get("age_group", "")).lower()
        occupation = str(demographics.get("occupation", "")).lower()
        region = str(demographics.get("region", "")).lower()

        adaptations = []
        personalized_body = request.base_text
        personalized_subject = request.subject

        if profile == "elderly" or "senior" in age_group or "elder" in age_group:
            adaptations.append("Applied respectful elder-friendly framing and priority support guidance (profile: elderly).")
            personalized_body = f"Respected Senior Citizens,\n\n{personalized_body}\n\nDedicated priority counters, seating, and helpline assistance are available at all service centers."
            if personalized_subject:
                personalized_subject = f"[Priority Support] {personalized_subject}"

        elif profile == "urban_youth" or "student" in occupation or "youth" in age_group or (region == "urban" and "youth" in profile):
            adaptations.append("Formatted for urban youth with mobile-first clarity and digital quick-action guidance (profile: urban_youth).")
            personalized_body = f"Quick Civic Update:\n\n{personalized_body}\n\nCheck schedules and register directly from your mobile portal in under 2 minutes."
            if personalized_subject:
                personalized_subject = f"[Youth Alert] {personalized_subject}"

        elif profile == "rural" or "farmer" in occupation or "agriculture" in occupation or "rural" in region:
            adaptations.append("Adapted for rural communities with plain vernacular clarity and Gram Panchayat desk details (profile: rural).")
            personalized_body = f"Rural & Community Advisory:\n\n{personalized_body}\n\nPlease visit your nearest Gram Panchayat desk or community health center (8 AM to 2 PM) for in-person assistance."
            if personalized_subject:
                personalized_subject = f"[Rural Advisory] {personalized_subject}"

        else:
            adaptations.append("Streamlined for high readability and broad citizen accessibility.")
            personalized_body = f"Important Public Announcement:\n\n{personalized_body}"

        return PersonalizationResponse(
            personalized_subject=personalized_subject,
            personalized_body=personalized_body,
            demographic_adaptations_made=adaptations,
            model="gemini-3.8-flash",
            metadata={"demographics_applied": demographics}
        )

