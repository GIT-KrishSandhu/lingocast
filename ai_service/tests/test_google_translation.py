import pytest
from unittest.mock import MagicMock
from app.config import settings
from app.schemas.translation import TranslationRequest
from app.services.translation.google_cloud import (
    GoogleCloudTranslationProvider,
    GoogleCloudTranslationConfigurationError,
    GoogleCloudTranslationProviderError,
)
from app.services.translation.cache import translation_cache
from app.services.translation.cost_guard import cost_guard


@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch):
    """Ensure clean cost guard and cache state before each test."""
    cost_guard.reset_for_tests()
    translation_cache.clear()
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_PROJECT_ID", "test-lingocast-project")


def create_mock_google_response(translated_text: str):
    """Helper to mock a Google Cloud Translation v3 API response."""
    mock_translation = MagicMock()
    mock_translation.translated_text = translated_text

    mock_response = MagicMock()
    mock_response.translations = [mock_translation]
    return mock_response


@pytest.mark.asyncio
async def test_google_cloud_successful_translation():
    """Verify successful translation with mocked Google client."""
    mock_client = MagicMock()
    mock_client.translate_text.return_value = create_mock_google_response("स्वच्छ जल समुदाय के स्वास्थ्य के लिए आवश्यक है।")

    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(
        text="Clean water is essential for community health.",
        source_language="en",
        target_language="hi",
    )

    response = await provider.translate(request)

    assert response.original_text == request.text
    assert response.translated_text == "स्वच्छ जल समुदाय के स्वास्थ्य के लिए आवश्यक है।"
    assert response.source_language == "en"
    assert response.target_language == "hi"
    assert response.provider == "google_cloud"
    assert response.metadata["model"] == "nmt"
    assert response.metadata["cache_hit"] is False
    assert response.metadata["billable_characters"] == len(request.text)

    # Verify Google client was called with expected parameters
    mock_client.translate_text.assert_called_once()
    call_args = mock_client.translate_text.call_args[1]
    assert call_args["request"]["source_language_code"] == "en"
    assert call_args["request"]["target_language_code"] == "hi"
    assert call_args["request"]["contents"] == [request.text]


@pytest.mark.asyncio
async def test_translation_caching_prevents_duplicate_api_calls():
    """A repeated translation request must hit cache with 0 billable chars and 0 API calls."""
    mock_client = MagicMock()
    mock_client.translate_text.return_value = create_mock_google_response("अनुवादित पाठ")

    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(
        text="Identical campaign announcement text.",
        source_language="en",
        target_language="hi",
    )

    # First call: executes remote API call
    res1 = await provider.translate(request)
    assert res1.metadata["cache_hit"] is False
    assert mock_client.translate_text.call_count == 1

    # Second call: must hit cache
    res2 = await provider.translate(request)
    assert res2.metadata["cache_hit"] is True
    assert res2.metadata["billable_characters"] == 0
    assert res2.translated_text == "अनुवादित पाठ"

    # API call count must remain 1!
    assert mock_client.translate_text.call_count == 1


@pytest.mark.asyncio
async def test_cache_invalidation():
    """Invalidating cached entry forces subsequent request to re-fetch from provider."""
    mock_client = MagicMock()
    mock_client.translate_text.return_value = create_mock_google_response("अनुवाद")

    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(text="Important Alert", source_language="en", target_language="hi")

    # Initial call
    await provider.translate(request)
    assert mock_client.translate_text.call_count == 1

    # Invalidate cache
    translation_cache.invalidate(
        text=request.text,
        source_lang=request.source_language,
        target_lang=request.target_language,
        provider="google_cloud",
        model="nmt",
    )

    # Call again: must call API again
    await provider.translate(request)
    assert mock_client.translate_text.call_count == 2


@pytest.mark.asyncio
async def test_missing_credentials_raises_configuration_error(monkeypatch):
    """Missing project ID must raise GoogleCloudTranslationConfigurationError."""
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_PROJECT_ID", None)
    provider = GoogleCloudTranslationProvider(project_id=None)

    request = TranslationRequest(text="Hello", source_language="en", target_language="hi")
    with pytest.raises(GoogleCloudTranslationConfigurationError) as exc_info:
        await provider.translate(request)

    assert "GOOGLE_CLOUD_PROJECT_ID" in str(exc_info.value)


@pytest.mark.asyncio
async def test_authentication_failure_raises_401():
    """PermissionDenied / Unauthenticated error from Google API must raise 401."""
    mock_client = MagicMock()
    mock_client.translate_text.side_effect = Exception("403 Permission denied: The caller does not have permission")

    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(text="Hello", source_language="en", target_language="hi")
    with pytest.raises(GoogleCloudTranslationProviderError) as exc_info:
        await provider.translate(request)

    assert exc_info.value.status_code == 401
    assert exc_info.value.error_type == "AUTHENTICATION_FAILED"


@pytest.mark.asyncio
async def test_rate_limit_exceeded_raises_429():
    """ResourceExhausted / 429 error from Google API must map to 429."""
    mock_client = MagicMock()
    mock_client.translate_text.side_effect = Exception("429 RESOURCE_EXHAUSTED: Quota exceeded for quota metric")

    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(text="Hello", source_language="en", target_language="hi")
    with pytest.raises(GoogleCloudTranslationProviderError) as exc_info:
        await provider.translate(request)

    assert exc_info.value.status_code == 429
    assert exc_info.value.error_type == "RATE_LIMIT_EXCEEDED"


@pytest.mark.asyncio
async def test_timeout_raises_504():
    """DeadlineExceeded / timeout error from Google API must map to 504."""
    mock_client = MagicMock()
    mock_client.translate_text.side_effect = Exception("504 DEADLINE_EXCEEDED: Timeout awaiting response")

    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(text="Hello", source_language="en", target_language="hi")
    with pytest.raises(GoogleCloudTranslationProviderError) as exc_info:
        await provider.translate(request)

    assert exc_info.value.status_code == 504
    assert exc_info.value.error_type == "TIMEOUT"


@pytest.mark.asyncio
async def test_invalid_language_pair_rejected_before_api_call():
    """Unsupported language must be rejected immediately without calling Google."""
    mock_client = MagicMock()
    provider = GoogleCloudTranslationProvider(
        project_id="test-lingocast-project",
        client_override=mock_client,
    )

    request = TranslationRequest(text="Hello", source_language="en", target_language="fr")
    with pytest.raises(ValueError) as exc_info:
        await provider.translate(request)

    assert "not in the supported 12-language catalog" in str(exc_info.value)
    mock_client.translate_text.assert_not_called()


def test_api_translate_with_google_cloud_provider(client, valid_auth_headers, monkeypatch):
    """Test full HTTP endpoint POST /api/v1/translate using Google Cloud Provider."""
    monkeypatch.setattr(settings, "ACTIVE_TRANSLATION_PROVIDER", "google_cloud")
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_PROJECT_ID", "test-project")

    mock_client = MagicMock()
    mock_client.translate_text.return_value = create_mock_google_response("स्वच्छ पेयजल सूचना")

    from unittest.mock import patch
    with patch("app.services.translation.google_cloud.GoogleCloudTranslationProvider._get_client", return_value=mock_client):
        payload = {
            "text": "Clean drinking water notice.",
            "source_language": "en",
            "target_language": "hi",
        }
        response = client.post("/api/v1/translate", json=payload, headers=valid_auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["translated_text"] == "स्वच्छ पेयजल सूचना"
        assert data["provider"] == "google_cloud"
        assert data["metadata"]["cache_hit"] is False
        assert data["metadata"]["billable_characters"] == len(payload["text"])


def test_api_translate_disabled_returns_403(client, valid_auth_headers, monkeypatch):
    """When TRANSLATION_ENABLED is False, POST /api/v1/translate returns 403 Forbidden."""
    monkeypatch.setattr(settings, "ACTIVE_TRANSLATION_PROVIDER", "google_cloud")
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", False)

    payload = {
        "text": "Test message.",
        "source_language": "en",
        "target_language": "hi",
    }
    response = client.post("/api/v1/translate", json=payload, headers=valid_auth_headers)
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "TRANSLATION_DISABLED"


def test_mock_provider_continues_to_function(client, valid_auth_headers, monkeypatch):
    """Verify the default mock provider continues to operate seamlessly for dev/tests."""
    monkeypatch.setattr(settings, "ACTIVE_TRANSLATION_PROVIDER", "mock")

    payload = {
        "text": "Universal vaccination schedule.",
        "source_language": "en",
        "target_language": "ta",
    }
    response = client.post("/api/v1/translate", json=payload, headers=valid_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "mock"
    assert "[TA]" in data["translated_text"]


@pytest.mark.asyncio
async def test_google_cloud_protects_and_restores_multiple_placeholders():
    """Placeholders must be protected with translate=no during NMT and restored cleanly."""
    from app.services.translation.google_cloud import (
        GoogleCloudTranslationProvider,
        protect_placeholders,
        restore_placeholders,
    )

    src = "Dear {{ recipient_name }}, {{ organization_name }} is in {{ city }}, {{ state }}."
    prepared, mime_type, tokens = protect_placeholders(src)
    assert mime_type == "text/html"
    assert len(tokens) == 4
    assert '<span translate="no">{{ recipient_name }}</span>' in prepared

    provider = GoogleCloudTranslationProvider(project_id="test-proj")
    mock_translation = MagicMock()
    mock_translation.translated_text = (
        'प्रिय <span translate="no">{{ recipient_name }}</span>, '
        '<span translate="no">{{ organization_name }}</span> '
        '<span translate="no">{{ city }}</span>, '
        '<span translate="no">{{ state }}</span> में है।'
    )
    mock_response = MagicMock()
    mock_response.translations = [mock_translation]

    mock_client = MagicMock()
    mock_client.translate_text.return_value = mock_response
    provider._client = mock_client

    req = TranslationRequest(text=src, source_language="en", target_language="hi")
    res = await provider.translate(req)

    call_req = mock_client.translate_text.call_args.kwargs["request"]
    assert call_req["mime_type"] == "text/html"
    assert "{{ recipient_name }}" in res.translated_text
    assert "{{ organization_name }}" in res.translated_text
    assert "{{ city }}" in res.translated_text
    assert "{{ state }}" in res.translated_text
    assert "<span" not in res.translated_text
    assert restore_placeholders(mock_translation.translated_text, tokens) == res.translated_text


