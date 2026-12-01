"""Synthetic access-control and session tests."""

from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.ai.copilot import COOKIE as COPILOT_COOKIE
from app.ai.envelopes import FinalMessage
from app.ai.llm import FakeLLMClient, FunctionCall, ModelReply
from app.core import auth
from app.core.config import Settings
from app.db.dependencies import get_db_session
from app.main import create_app
from tests.api.test_excel_exports import SyntheticReportRunner

PREFIX = "/api/v1"
PASSWORDS = {
    "viewer": "synthetic-viewer-only",
    "analyst": "synthetic-analyst-only",
    "admin": "synthetic,admin:only",
}
REPORT = {"format": "xlsx", "aggregate": "count", "group_by": "region"}


def settings(tmp_path: Path) -> Settings:
    return Settings(
        app_env="test",
        auth_mode="dev",
        auth_signing_key=SecretStr("synthetic-test-signing-key-with-32-bytes"),
        auth_dev_viewer_password=SecretStr(PASSWORDS["viewer"]),
        auth_dev_analyst_password=SecretStr(PASSWORDS["analyst"]),
        auth_dev_admin_password=SecretStr(PASSWORDS["admin"]),
        copilot_export_dir=str(tmp_path),
        copilot_export_signing_key=SecretStr("synthetic-test-key-for-exports-only"),
    )


def sign_in(client: TestClient, role: str) -> None:
    response = client.post(
        f"{PREFIX}/auth/login", json={"username": role, "password": PASSWORDS[role]}
    )
    assert response.status_code == 200
    assert response.json() == {"role": role}
    assert "HttpOnly" in response.headers["set-cookie"]


@pytest.mark.parametrize("role", [None, "viewer", "analyst", "admin"])
def test_register_and_quality_role_matrix(tmp_path: Path, role: str | None) -> None:
    application = create_app(settings(tmp_path))

    def reached_database_dependency() -> None:
        raise HTTPException(418, "authorized")

    application.dependency_overrides[get_db_session] = reached_database_dependency
    browser = TestClient(application)
    if role is not None:
        sign_in(browser, role)
    register = browser.get(f"{PREFIX}/assets")
    assert register.status_code == (418 if role else 401)
    assert register.headers["cache-control"] == "private, no-store"
    assert browser.get(f"{PREFIX}/data-quality/summary").status_code == (418 if role else 401)
    expected = {None: 401, "viewer": 403, "analyst": 418, "admin": 418}[role]
    assert browser.get(f"{PREFIX}/assets/export.csv").status_code == expected
    assert browser.get(f"{PREFIX}/data-quality/issues").status_code == expected


def test_signed_session_expires_and_rejects_tampering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    configured = settings(tmp_path)
    app = create_app(configured)
    issued = 2000000000
    monkeypatch.setattr(auth, "time", lambda: issued)
    browser = TestClient(app)
    login_url = f"{PREFIX}/auth/login"
    malformed = browser.post(login_url, json={"password": "synthetic-secret-must-not-echo"})
    assert malformed.status_code == 422
    assert "synthetic-secret-must-not-echo" not in malformed.text
    assert (
        browser.post(login_url, json={"username": "admin", "password": "wrong"}).status_code == 401
    )
    assert (
        browser.post(
            login_url,
            json={"username": "viewer", "password": PASSWORDS["viewer"]},
            headers={"Origin": "https://outside.test"},
        ).status_code
        == 403
    )
    sign_in(browser, "viewer")
    session_url = f"{PREFIX}/auth/session"
    assert browser.get(session_url).json() == {"role": "viewer"}
    cookie = browser.cookies.get(auth.COOKIE)
    assert cookie is not None
    forged = TestClient(app)
    forged.cookies.set(auth.COOKIE, cookie.replace("viewer.", "admin.", 1))
    assert forged.get(session_url).status_code == 401
    monkeypatch.setattr(auth, "time", lambda: issued + configured.auth_session_seconds)
    assert browser.get(session_url).status_code == 401


def test_report_permissions_apply_to_tools_and_downloads(tmp_path: Path) -> None:
    provider = FakeLLMClient(
        [
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="report_builder",
                        call_id="viewer-report",
                        arguments='{"format":"xlsx","aggregate":"count","group_by":"region"}',
                    )
                ],
            )
        ]
    )
    application = create_app(
        settings(tmp_path), llm_client=provider, asset_runner=SyntheticReportRunner()
    )
    viewer = TestClient(application)
    sign_in(viewer, "viewer")
    chat = viewer.post(f"{PREFIX}/copilot/chat", json={"message": "Generate Excel"})
    assert chat.status_code == 200
    final = chat.text.split("event: final\ndata: ", 1)[1].splitlines()[0]
    assert FinalMessage.model_validate_json(final).envelopes == []
    assert not list(tmp_path.glob("*.xlsx"))

    report_url = f"{PREFIX}/copilot/reports"
    assert viewer.post(report_url, json=REPORT).status_code == 403
    assert TestClient(application).post(report_url, json=REPORT).status_code == 401
    analyst = TestClient(application)
    sign_in(analyst, "analyst")
    issued = analyst.post(report_url, json=REPORT)
    assert issued.status_code == 200
    href = issued.json()["ui"]["export"]["download"]["download_url"]
    assert analyst.get(href).status_code == 200
    assert viewer.get(href).status_code == 403

    admin = TestClient(application)
    sign_in(admin, "admin")
    session_cookie = analyst.cookies.get(COPILOT_COOKIE)
    assert session_cookie is not None
    admin.cookies.set(COPILOT_COOKIE, session_cookie)
    assert admin.get(href).status_code == 404
    assert admin.post(report_url, json=REPORT).status_code == 200


def test_production_cannot_enable_development_accounts(tmp_path: Path) -> None:
    configured = settings(tmp_path).model_copy(update={"app_env": "production"})
    browser = TestClient(create_app(configured))
    assert browser.get("/health").status_code == 200
    assert browser.get(f"{PREFIX}/assets").status_code == 503
    assert (
        browser.post(
            f"{PREFIX}/auth/login", json={"username": "admin", "password": PASSWORDS["admin"]}
        ).status_code
        == 404
    )
