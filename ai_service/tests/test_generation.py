import pytest
from unittest.mock import AsyncMock, patch
from app.schemas.generation import ContentGenerationResponse


def test_generation_request_validation(client, valid_auth_headers):
    """Validation: missing campaign_title must return 422 Unprocessable Entity."""
    payload = {
        # campaign_title missing
        "campaign_type": "AWARENESS",
        "requested_content_type": "ANNOUNCEMENT",
    }
    response = client.post(
        "/api/v1/generate/content",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 422


def test_missing_gemini_credentials_returns_503(client, valid_auth_headers, monkeypatch):
    """Missing Gemini API key returns 503 Service Unavailable with actionable message."""
    from app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    payload = {
        "campaign_title": "Flood Relief Advisory",
        "campaign_description": "Alerting citizens about rising river water levels.",
        "campaign_type": "EMERGENCY",
        "requested_content_type": "ALERT",
        "requested_language": "en",
        "channel_type": "SMS",
    }
    response = client.post(
        "/api/v1/generate/content",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 503
    data = response.json()
    assert data["detail"]["code"] == "GEMINI_NOT_CONFIGURED"
    assert "GEMINI_API_KEY" in data["detail"]["message"]


@pytest.mark.asyncio
async def test_mocked_gemini_generation_success(client, valid_auth_headers):
    """Verify end-to-end response parsing with mocked Gemini client output."""
    mock_result = ContentGenerationResponse(
        subject="Important: Flood Relief Advisory for North District",
        body="River water levels are rising. Please proceed to the designated high-ground shelters.",
        output_language="en",
        requested_content_type="ALERT",
        channel_type="SMS",
        model="gemini-3.8-flash",
        metadata={"is_mock": True, "latency_ms": 12},
    )

    with patch(
        "app.api.v1.router.GeminiClient.generate_content",
        new=AsyncMock(return_value=mock_result),
    ):
        payload = {
            "campaign_title": "Flood Relief Advisory",
            "campaign_description": "Alerting citizens about rising river water levels.",
            "campaign_type": "EMERGENCY",
            "requested_content_type": "ALERT",
            "requested_language": "en",
            "channel_type": "SMS",
        }
        response = client.post(
            "/api/v1/generate/content",
            json=payload,
            headers=valid_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["subject"] == "Important: Flood Relief Advisory for North District"
        assert "River water levels" in data["body"]
        assert data["model"] == "gemini-3.8-flash"
        assert data["output_language"] == "en"
        assert data["requested_content_type"] == "ALERT"
        assert data["metadata"]["is_mock"] is True


def test_gemini_provider_error_handling(client, valid_auth_headers):
    """Verify GeminiProviderError translates to appropriate HTTP error status."""
    from app.services.gemini_client import GeminiProviderError

    with patch(
        "app.api.v1.router.GeminiClient.generate_content",
        side_effect=GeminiProviderError("Rate limit exceeded", status_code=429, error_type="QUOTA_EXCEEDED"),
    ):
        payload = {
            "campaign_title": "Test Campaign",
            "campaign_type": "AWARENESS",
            "requested_content_type": "ANNOUNCEMENT",
        }
        response = client.post(
            "/api/v1/generate/content",
            json=payload,
            headers=valid_auth_headers,
        )
        assert response.status_code == 429
        data = response.json()
        assert data["detail"]["code"] == "QUOTA_EXCEEDED"

