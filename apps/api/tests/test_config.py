"""Tests for typed environment configuration."""

import pytest
from pydantic import SecretStr

from app.core.config import Settings


def test_settings_parse_json_cors_origins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", '["https://command.example"]')

    settings = Settings()

    assert settings.cors_origins == ["https://command.example"]


def test_database_url_is_secret() -> None:
    settings = Settings(database_url=SecretStr("postgresql+psycopg://user:password@db/database"))

    assert isinstance(settings.database_url, SecretStr)
    assert "password" not in repr(settings.database_url)
