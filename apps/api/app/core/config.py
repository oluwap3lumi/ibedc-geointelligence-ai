"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validate runtime configuration at the application boundary."""

    app_name: str = "IBEDC GeoIntelligence API"
    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    auth_mode: Literal["disabled", "dev"] = "disabled"
    auth_signing_key: SecretStr | None = None
    auth_dev_viewer_password: SecretStr | None = None
    auth_dev_analyst_password: SecretStr | None = None
    auth_dev_admin_password: SecretStr | None = None
    auth_session_seconds: int = Field(default=900, ge=60, le=3600)
    auth_login_requests_per_minute: int = Field(default=10, ge=1, le=60)
    audit_database_url: SecretStr | None = None
    database_url: SecretStr | None = None
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    v1_states: tuple[str, ...] = ("OYO", "OGUN", "KWARA")
    data_snapshot_date: str = "2026-10-30"
    copilot_enabled: bool = False
    copilot_database_url: SecretStr | None = None
    copilot_query_timeout_ms: int = Field(default=3000, ge=100, le=10_000)
    copilot_export_signing_key: SecretStr | None = None
    copilot_export_dir: str = "exports/copilot"
    openai_api_key: SecretStr | None = None
    openai_model: str | None = None
    openai_temperature: float | None = Field(default=None, ge=0, le=2)
    copilot_timeout_seconds: float = Field(default=30, gt=0, le=120)
    copilot_requests_per_minute: int = Field(default=20, ge=1, le=120)
    copilot_downloads_per_minute: int = Field(default=60, ge=1, le=120)
    copilot_export_retention_seconds: int = Field(default=3600, ge=900, le=86400)
    copilot_export_cleanup_seconds: int = Field(default=300, ge=30, le=3600)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide validated settings instance."""

    return Settings()
