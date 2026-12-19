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


@pytest.mark.asyncio
async def test_gemini_fallback_model_on_503():
    """Verify GeminiClient immediately falls back to backup model when primary returns 503."""
    from types import SimpleNamespace
    from app.schemas.generation import ContentGenerationRequest
    from app.services.gemini_client import GeminiClient

    calls = []

    def fake_generate_content(model, contents, config):
        calls.append(model)
        if model == "gemini-3.5-flash-lite":
            raise RuntimeError("503 UNAVAILABLE. High demand.")
        return SimpleNamespace(text='{"subject": "Backup Subject", "body": "Backup Body"}')

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate_content))

    with patch("google.genai.Client", return_value=fake_client):
        gc = GeminiClient(
            api_key="test-valid-key-123456",
            model="gemini-3.5-flash-lite",
            fallback_models=["gemini-3.5-flash", "gemini-3.6-flash"],
        )
        req = ContentGenerationRequest(
            campaign_title="Water Safety",
            campaign_description="Boil water",
            campaign_type="AWARENESS",
            requested_content_type="ANNOUNCEMENT",
            requested_language="en",
            channel_type="EMAIL",
        )
        res = await gc.generate_content(req)

    assert calls == ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
    assert res.model == "gemini-3.5-flash"
    assert res.subject == "Backup Subject"
    assert res.body == "Backup Body"
    assert res.metadata["fallback_used"] is True


def test_prompt_contains_double_brace_placeholders():
    """Ensure f-string escaping preserves literal {{...}} double-brace placeholders in prompts."""
    from app.schemas.generation import ContentGenerationRequest
    from app.services.prompt_templates import PromptTemplateEngine

    req = ContentGenerationRequest(
        campaign_title="Water Safety",
        campaign_description="Boil water",
        campaign_type="AWARENESS",
        requested_content_type="ANNOUNCEMENT",
        requested_language="en",
        channel_type="EMAIL",
    )
    prompt = PromptTemplateEngine.build_prompt(req)
    assert "{{recipient_name}}" in prompt
    assert "{{city}}" in prompt
    assert "{{organization_name}}" in prompt
    assert "{{contact_info}}" in prompt


def test_extract_subject_and_body_from_truncated_json():
    """Ensure truncated JSON from Gemini still yields clean subject and body without raw JSON wrapper."""
    from app.services.gemini_client import _extract_subject_and_body

    truncated = '{"subject": "Alert for {{city}}", "body": "Dear {{recipient_name}},\\n\\nStay safe in {{city}}.'
    subject, body = _extract_subject_and_body(truncated, "Fallback")
    assert subject == "Alert for {{city}}"
    assert body == "Dear {{recipient_name}},\n\nStay safe in {{city}}."

