"""Synthetic checks for request limits, headers and automatic export cleanup."""

import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import request_logging
from app.core.config import Settings
from app.core.request_limits import BODY_LIMITS
from app.main import create_app
from tests.api.test_auth import PREFIX, REPORT, settings, sign_in
from tests.api.test_excel_exports import SyntheticReportRunner


def test_body_limit_is_enforced_before_json_parsing() -> None:
    application = create_app(Settings(app_env="test"))
    client = TestClient(application)
    for path, limit in BODY_LIMITS.items():
        too_large = client.post(path, content=b"x" * (limit + 1))
        assert too_large.status_code == 413
        assert too_large.headers["x-content-type-options"] == "nosniff"
        assert too_large.headers["x-frame-options"] == "DENY"

    def chunks() -> Iterator[bytes]:
        yield b"x" * 4096
        yield b"x" * 4096
        yield b"x"

    login = f"{PREFIX}/auth/login"
    assert client.post(login, content=chunks()).status_code == 413
    assert client.post(login, content=b"x" * 8192).status_code != 413


def test_request_log_uses_route_templates_and_internal_references(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    application = create_app(Settings(app_env="test"))
    events: list[dict[str, object]] = []

    def capture(_message: str, *, extra: dict[str, object]) -> None:
        events.append(extra)

    monkeypatch.setattr(request_logging.logger, "info", capture)
    client = TestClient(application)
    response = client.get(
        f"{PREFIX}/copilot/exports/synthetic-private-token",
        headers={"X-Request-ID": "synthetic-client-id"},
    )
    assert response.status_code == 404
    assert events[-1]["path"] == f"{PREFIX}/copilot/exports/{{token}}"
    assert events[-1]["request_id"] != "synthetic-client-id"


def test_login_limit_persists_across_cookie_jars(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    configured = settings(tmp_path).model_copy(update={"auth_login_requests_per_minute": 1})
    application = create_app(configured)
    now = 120.0
    monkeypatch.setattr("app.core.request_limits.monotonic", lambda: now)
    login = f"{PREFIX}/auth/login"
    credentials = {"username": "admin", "password": "wrong"}
    assert TestClient(application).post(login, json=credentials).status_code == 401
    blocked = TestClient(application).post(login, json=credentials)
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "60"
    now += 60
    assert TestClient(application).post(login, json=credentials).status_code == 401


def test_cleanup_and_download_limits_keep_current_exports(tmp_path: Path) -> None:
    configured = settings(tmp_path).model_copy(update={"copilot_downloads_per_minute": 1})
    stale = [tmp_path / f"{'a' * 32}.xlsx", tmp_path / f"{'b' * 32}.tmp"]
    unrelated = tmp_path / "manual.xlsx"
    fresh = tmp_path / f"{'c' * 32}.pdf"
    for artifact in [*stale, unrelated, fresh]:
        artifact.write_text("synthetic", encoding="utf-8")
    old = time.time() - configured.copilot_export_retention_seconds - 60
    for artifact in [*stale, unrelated]:
        os.utime(artifact, (old, old))
    folder = tmp_path / f"{'d' * 32}.pdf"
    folder.mkdir()
    os.utime(folder, (old, old))
    application = create_app(configured, asset_runner=SyntheticReportRunner())
    with TestClient(application) as client:
        assert all(not artifact.exists() for artifact in stale)
        assert unrelated.exists() and fresh.exists() and folder.is_dir()
        sign_in(client, "analyst")
        generated = client.post(f"{PREFIX}/copilot/reports", json=REPORT)
        assert generated.status_code == 200
        href = generated.json()["ui"]["export"]["download"]["download_url"]
        download = client.get(href)
        assert download.status_code == 200
        assert download.headers["referrer-policy"] == "no-referrer"
        assert client.get(href).status_code == 429
