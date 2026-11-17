"""Tests for the unauthenticated liveness contract."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health_returns_liveness_contract() -> None:
    client = TestClient(create_app(Settings(app_env="test")))

    response = client.get("/health", headers={"X-Request-ID": "test-request-1"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "api", "environment": "test"}
    assert response.headers["X-Request-ID"] == "test-request-1"


def test_health_replaces_invalid_request_id() -> None:
    client = TestClient(create_app(Settings(app_env="test")))

    response = client.get("/health", headers={"X-Request-ID": "invalid request id"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "invalid request id"
