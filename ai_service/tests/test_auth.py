def test_missing_auth_header_rejected(client):
    """Requests to protected endpoints without auth headers must return 401."""
    payload = {
        "campaign_title": "Test Campaign",
        "campaign_type": "AWARENESS",
        "requested_content_type": "ANNOUNCEMENT",
    }
    response = client.post("/api/v1/generate/content", json=payload)
    assert response.status_code == 401
    data = response.json()
    assert data["detail"]["code"] == "AUTHENTICATION_FAILED"


def test_invalid_auth_header_rejected(client, invalid_auth_headers):
    """Requests with wrong internal service key must return 401."""
    payload = {
        "campaign_title": "Test Campaign",
        "campaign_type": "AWARENESS",
        "requested_content_type": "ANNOUNCEMENT",
    }
    response = client.post(
        "/api/v1/generate/content",
        json=payload,
        headers=invalid_auth_headers,
    )
    assert response.status_code == 401
    data = response.json()
    assert data["detail"]["code"] == "AUTHENTICATION_FAILED"


def test_valid_custom_header_accepted(client, valid_auth_headers, monkeypatch):
    """Requests with valid X-Internal-Service-Key must pass authentication."""
    # Ensure missing key raises 503 instead of 401, showing auth succeeded
    from app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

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
    # Auth passed, so it reached generation logic (which returns 503 because key is not configured)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "GEMINI_NOT_CONFIGURED"


def test_valid_bearer_auth_accepted(client, valid_bearer_headers, monkeypatch):
    """Requests with valid Authorization: Bearer <key> must pass authentication."""
    from app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    payload = {
        "campaign_title": "Test Campaign",
        "campaign_type": "AWARENESS",
        "requested_content_type": "ANNOUNCEMENT",
    }
    response = client.post(
        "/api/v1/generate/content",
        json=payload,
        headers=valid_bearer_headers,
    )
    assert response.status_code == 503

