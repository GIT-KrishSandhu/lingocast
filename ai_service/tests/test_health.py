def test_root_health_endpoint(client):
    """Test GET /health returns 200 OK and valid health schema."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "lingocast-ai-service"
    assert data["version"] == "1.0.0"
    assert "environment" in data
    assert "gemini_configured" in data
    assert "gemini_model" in data
    assert data["gemini_model"] == "gemini-3.8-flash"
    assert "active_translation_provider" in data
    # Ensure no credentials or keys are exposed
    assert "api_key" not in data
    assert "internal_service_key" not in data


def test_api_v1_health_endpoint(client):
    """Test GET /api/v1/health returns 200 OK."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "lingocast-ai-service"

