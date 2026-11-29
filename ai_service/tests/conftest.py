import pytest
import os

# Set testing environment variables before importing app
os.environ["ENVIRONMENT"] = "testing"
os.environ["INTERNAL_SERVICE_KEY"] = "test-internal-service-key-12345"
os.environ["ACTIVE_TRANSLATION_PROVIDER"] = "mock"
os.environ["GEMINI_MODEL"] = "gemini-3.8-flash"

from fastapi.testclient import TestClient
from app.main import app
from app.config import settings


@pytest.fixture
def client():
    """Test client for synchronous endpoint testing."""
    return TestClient(app)


@pytest.fixture
def valid_auth_headers():
    """Valid internal authentication headers."""
    return {"X-Internal-Service-Key": "test-internal-service-key-12345"}


@pytest.fixture
def valid_bearer_headers():
    """Valid bearer authorization headers."""
    return {"Authorization": "Bearer test-internal-service-key-12345"}


@pytest.fixture
def invalid_auth_headers():
    """Invalid internal authentication headers."""
    return {"X-Internal-Service-Key": "wrong-secret-token"}

