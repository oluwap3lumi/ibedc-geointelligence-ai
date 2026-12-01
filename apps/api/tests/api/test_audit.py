"""Verify persistent auditing with a synthetic database and signed sessions."""

import os
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.ai.llm import FakeLLMClient, FunctionCall, ModelReply
from app.db.dependencies import get_db_session
from app.main import create_app
from app.services.assets import AssetPage
from tests.api.test_auth import PREFIX, REPORT, settings, sign_in
from tests.api.test_excel_exports import SyntheticReportRunner


def test_persistent_admin_audit_trail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is required for the synthetic PostGIS audit test")
    configured = settings(tmp_path).model_copy(
        update={"audit_database_url": SecretStr(database_url)}
    )
    fake = FakeLLMClient(
        [
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="report_builder",
                        call_id="synthetic-denied",
                        arguments='{"format":"xlsx","aggregate":"count","group_by":"region"}',
                    )
                ],
            ),
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="asset_query",
                        call_id="synthetic-query",
                        arguments='{"aggregate":"count","group_by":"region"}',
                    )
                ],
            ),
        ]
    )
    app = create_app(configured, llm_client=fake, asset_runner=SyntheticReportRunner())
    app.dependency_overrides[get_db_session] = lambda: None

    def empty_asset_page(*_args: Any, **_kwargs: Any) -> AssetPage:
        return AssetPage(rows=[], total=0, page=1, page_size=50)

    monkeypatch.setattr("app.api.v1.router.list_assets", empty_asset_page)
    audit = f"{PREFIX}/admin/audit"
    assert TestClient(app).get(audit).status_code == 401
    for role in ("viewer", "analyst"):
        browser = TestClient(app)
        sign_in(browser, role)
        assert browser.get(audit).status_code == 403
        if role == "viewer":
            assert (
                browser.post(
                    f"{PREFIX}/copilot/chat", json={"message": "synthetic-private-export"}
                ).status_code
                == 200
            )
    admin = TestClient(app)
    sign_in(admin, "admin")
    assert (
        admin.get(
            f"{PREFIX}/assets",
            params={"state": "OYO", "search": "synthetic-private-search"},
            headers={"X-Request-ID": "synthetic-untrusted-reference"},
        ).status_code
        == 200
    )
    assert (
        admin.post(
            f"{PREFIX}/copilot/chat", json={"message": "synthetic-private-prompt"}
        ).status_code
        == 200
    )
    export = admin.post(f"{PREFIX}/copilot/reports", json=REPORT)
    assert export.status_code == 200
    href = export.json()["ui"]["export"]["download"]["download_url"]
    assert admin.get(href).status_code == 200
    page = admin.get(audit, params={"actor_role": "admin", "limit": 5})
    assert page.status_code == 200
    events = page.json()["events"]
    assert [event["action"] for event in events] == [
        "export_download",
        "export_create",
        "tool",
        "query",
        "login",
    ]
    assert events[0]["endpoint"] == f"{PREFIX}/copilot/exports/{{token}}"
    assert events[2]["tool"] == "asset_query"
    assert events[3]["row_count"] == 0
    assert events[3]["filters"] == ["search", "state=OYO"]
    assert len({event["session_ref"] for event in events}) == 1
    for secret in ("synthetic-private", "synthetic-untrusted-reference", href):
        assert secret not in page.text

    filtered = admin.get(audit, params={"action": "tool", "actor_role": "admin", "limit": 1}).json()
    assert filtered["events"][0]["id"] == events[2]["id"]
    denied = admin.get(audit, params={"action": "tool", "actor_role": "viewer", "limit": 1}).json()
    assert denied["events"][0]["tool"] == "report_builder"
    assert denied["events"][0]["status_code"] == 403
    older = admin.get(audit, params={"before": events[3]["id"], "limit": 1}).json()
    assert older["events"][0]["id"] == events[4]["id"]
