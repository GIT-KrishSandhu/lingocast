import pytest


def test_sentiment_and_tone_analysis(client, valid_auth_headers):
    """Verify sentiment, tone detection, and reading ease calculation."""
    payload = {
        "text": "Critical flash flood warning! Evacuate low-lying areas immediately. Emergency response teams are deployed. Call helpline 112 for shelter locations.",
        "language": "en",
        "target_tone": "urgent"
    }
    response = client.post(
        "/api/v1/analyze/sentiment-tone",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["urgency_level"] == "CRITICAL"
    assert data["detected_tone"] == "urgent"
    assert "reading_ease_score" in data
    assert isinstance(data["tone_improvement_suggestions"], list)


def test_audience_personalization_elderly(client, valid_auth_headers):
    """Verify audience demographic personalization for senior citizens."""
    payload = {
        "base_text": "Annual health checkup camp will be conducted this Saturday from 9 AM at Community Hall.",
        "subject": "Community Health Camp",
        "campaign_type": "AWARENESS",
        "language": "en",
        "target_demographics": {
            "age_group": "senior_citizens",
            "region": "urban"
        },
        "tone_preference": "empathetic"
    }
    response = client.post(
        "/api/v1/generate/personalized",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "Senior Citizens" in data["personalized_body"]
    assert len(data["demographic_adaptations_made"]) > 0


def test_compliance_validation_passed(client, valid_auth_headers):
    """Verify compliant awareness announcement passes validation."""
    payload = {
        "text": "Statewide Polio Immunization Day is scheduled for this Sunday. All children aged 0-5 are eligible. Please visit your nearest primary healthcare center.",
        "subject": "National Immunization Day",
        "campaign_type": "AWARENESS",
        "language": "en",
        "channel_type": "EMAIL"
    }
    response = client.post(
        "/api/v1/validate/compliance",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["compliance_status"] == "PASSED"
    assert data["overall_quality_score"] >= 80.0
    assert data["ai_recommendation"] == "RECOMMEND_APPROVAL"


def test_compliance_validation_sms_length_failure(client, valid_auth_headers):
    """Verify SMS exceeding 160 characters is flagged/failed."""
    long_sms = "This is a very long SMS text that deliberately exceeds the one hundred and sixty character threshold established by telecommunication standards for single SMS messages across mobile service networks."
    payload = {
        "text": long_sms,
        "campaign_type": "AWARENESS",
        "channel_type": "SMS"
    }
    response = client.post(
        "/api/v1/validate/compliance",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["compliance_status"] == "FAILED"
    assert "Channel limit exceeded" in data["rule_violations"][0]


def test_sentiment_analysis_indic_language_handling(client, valid_auth_headers):
    """Verify Indian-language text uses Indic accessibility index and includes language caveats."""
    payload = {
        "text": "पानी अनमोल है। कृपया मानसून के मौसम में पीने के पानी को उबालकर पिएं।",
        "language": "hi",
        "target_tone": "informative"
    }
    response = client.post(
        "/api/v1/analyze/sentiment-tone",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "reading_ease_score" in data
    assert data["metadata"]["analyzed_language"] == "hi"
    assert data["metadata"]["reading_ease_method"] == "indic_accessibility_index"
    assert "Flesch formula is English-specific" in data["metadata"]["reading_ease_limitation"]
    assert any("Language Note" in s for s in data["tone_improvement_suggestions"])


