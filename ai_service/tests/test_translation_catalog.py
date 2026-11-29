import pytest
from app.services.translation.catalog import (
    SUPPORTED_LANGUAGES,
    INDICTRANS2_TO_APP,
    is_supported_language,
    to_indictrans2_code,
    to_app_code,
    validate_language_pair,
    list_supported_languages,
)


def test_catalog_contains_exactly_thirteen_languages():
    """Verify all 13 approved languages (including Urdu) are present in the catalog."""
    expected_codes = {
        "en", "hi", "bn", "mr", "te", "ta", "kn", "ml", "gu", "pa", "or", "as", "ur"
    }
    assert set(SUPPORTED_LANGUAGES.keys()) == expected_codes
    assert len(SUPPORTED_LANGUAGES) == 13


def test_bidirectional_code_mappings():
    """Verify each application code maps to its IndicTrans2 code and back."""
    test_cases = [
        ("en", "eng_Latn"),
        ("hi", "hin_Deva"),
        ("bn", "ben_Beng"),
        ("mr", "mar_Deva"),
        ("te", "tel_Telu"),
        ("ta", "tam_Taml"),
        ("kn", "kan_Knda"),
        ("ml", "mal_Mlym"),
        ("gu", "guj_Gujr"),
        ("pa", "pan_Guru"),
        ("or", "ory_Orya"),
        ("as", "asm_Beng"),
        ("ur", "urd_Arab"),
    ]

    for app_code, indic_code in test_cases:
        assert to_indictrans2_code(app_code) == indic_code
        assert to_app_code(indic_code) == app_code
        assert is_supported_language(app_code) is True


def test_unsupported_language_rejection():
    """Verify unsupported languages are properly flagged."""
    assert is_supported_language("fr") is False
    assert is_supported_language("es") is False
    assert to_indictrans2_code("de") is None


def test_language_pair_validation():
    """Verify valid and invalid translation pairs."""
    # Valid
    valid, err = validate_language_pair("en", "hi")
    assert valid is True
    assert err is None

    valid, err = validate_language_pair("hi", "ta")
    assert valid is True
    assert err is None

    # Identical languages
    valid, err = validate_language_pair("en", "en")
    assert valid is False
    assert "identical" in err

    # Unsupported source
    valid, err = validate_language_pair("fr", "hi")
    assert valid is False
    assert "Source language" in err

    # Unsupported target
    valid, err = validate_language_pair("en", "de")
    assert valid is False
    assert "Target language" in err


def test_get_languages_api_endpoint(client):
    """Verify GET /api/v1/languages returns the 13 languages including Urdu."""
    response = client.get("/api/v1/languages")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 13
    codes = {item["app_code"] for item in data["languages"]}
    assert "hi" in codes
    assert "en" in codes
    assert "ta" in codes
    assert "ur" in codes


def test_translate_api_endpoint_with_mock_provider(client, valid_auth_headers):
    """Verify POST /api/v1/translate works with the default mock provider."""
    payload = {
        "text": "Clean water is essential for community health.",
        "source_language": "en",
        "target_language": "hi",
        "domain": "healthcare",
    }
    response = client.post(
        "/api/v1/translate",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["original_text"] == payload["text"]
    assert data["source_language"] == "en"
    assert data["target_language"] == "hi"
    assert data["provider"] == "mock"
    assert "[HI]" in data["translated_text"]
    assert data["metadata"]["source_indictrans2_code"] == "eng_Latn"
    assert data["metadata"]["target_indictrans2_code"] == "hin_Deva"


def test_translate_api_invalid_pair_returns_400(client, valid_auth_headers):
    """Verify invalid language pair in translate endpoint returns 400 Bad Request."""
    payload = {
        "text": "Hello world",
        "source_language": "en",
        "target_language": "fr",  # Not in 12 languages
    }
    response = client.post(
        "/api/v1/translate",
        json=payload,
        headers=valid_auth_headers,
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "INVALID_LANGUAGE_PAIR"

