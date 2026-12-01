"""Tests for unauthenticated liveness and readiness."""

import os

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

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


def test_readiness_is_independent_of_process_liveness() -> None:
    client = TestClient(create_app(Settings(app_env="production", database_url=None)))
    assert client.get("/health").status_code == 200
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"ready": False}
    assert response.headers["cache-control"] == "no-store"


def test_migrated_synthetic_postgis_is_ready() -> None:
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is required for the synthetic PostGIS readiness test")
    app = create_app(Settings(app_env="production", database_url=SecretStr(database_url)))
    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 200
        assert response.json() == {"ready": True}
