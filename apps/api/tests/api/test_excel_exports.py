"""Exercise real workbook generation and download authorization with synthetic data."""

import base64
import io
import re
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from PIL import Image
from pydantic import SecretStr

from app.ai.envelopes import FinalMessage
from app.ai.llm import FakeLLMClient, FunctionCall, ModelReply
from app.ai.query_builder import QuerySpec
from app.core.config import Settings
from app.main import create_app
from app.services import report_exports


class SyntheticReportRunner:
    """Return one synthetic group with a formula-like label."""

    def execute(self, spec: QuerySpec) -> list[dict[str, str | int]]:
        assert spec.aggregate == "count" and spec.group_by == "region"
        return [
            {
                "group": "=1+1",
                "value": 7,
                "used": 7,
                "eligible": 7,
                "_total": 7,
                "_used": 7,
                "_groups": 1,
            }
        ]


def test_excel_download_is_session_bound_and_contains_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    issued_at = 1_800_000_000
    clock = SimpleNamespace(time=lambda: issued_at)
    monkeypatch.setattr(report_exports, "time", clock)
    fake = FakeLLMClient(
        [
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="report_builder",
                        call_id="report-1",
                        arguments='{"format":"xlsx","aggregate":"count","group_by":"region"}',
                    )
                ],
            )
        ]
    )
    settings = Settings(
        app_env="test",
        copilot_export_dir=str(tmp_path),
        copilot_export_signing_key=SecretStr("synthetic-signing-key-for-fixture-only"),
    )
    app = create_app(settings, llm_client=fake, asset_runner=SyntheticReportRunner())
    owner = TestClient(app)
    result = owner.post("/api/v1/copilot/chat", json={"message": "Excel report"})
    final = result.text.split("event: final\ndata: ", 1)[1].splitlines()[0]
    report = FinalMessage.model_validate_json(final).envelopes[-1]
    assert report.ui and report.ui.export
    download = report.ui.export["download"]
    assert isinstance(download, dict)
    url = download["download_url"]
    assert isinstance(url, str)
    assert TestClient(app).get(url).status_code == 404
    last = "0" if url[-1] != "0" else "1"
    assert owner.get(url[:-1] + last).status_code == 404
    response = owner.get(url)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    workbook = load_workbook(io.BytesIO(response.content))
    assert workbook["Summary"]["B2"].value == 7
    assert workbook["Breakdown"]["A2"].value == "=1+1"
    assert workbook["Breakdown"]["A2"].data_type == "s"
    assert workbook["Notes & coverage"]["B2"].value == "2026-10-30"
    workbook.close()
    with monkeypatch.context() as expiry:
        expiry.setattr(clock, "time", lambda: issued_at + report_exports.TTL_SECONDS)
        assert owner.get(url).status_code == 404
    assert owner.get(url).status_code == 200
    assert owner.post("/api/v1/copilot/reset").status_code == 204
    assert owner.get(url).status_code == 404


def test_pdf_download_contains_report_evidence(tmp_path: Path) -> None:
    fake = FakeLLMClient(
        [
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="report_builder",
                        call_id="report-pdf",
                        arguments='{"format":"pdf","aggregate":"count","group_by":"region"}',
                    )
                ],
            )
        ]
    )
    settings = Settings(
        app_env="test",
        copilot_export_dir=str(tmp_path),
        copilot_export_signing_key=SecretStr("synthetic-signing-key-for-fixture-only"),
    )
    app = create_app(settings, llm_client=fake, asset_runner=SyntheticReportRunner())
    owner = TestClient(app)
    result = owner.post("/api/v1/copilot/chat", json={"message": "Executive PDF"})
    final = result.text.split("event: final\ndata: ", 1)[1].splitlines()[0]
    report = FinalMessage.model_validate_json(final).envelopes[-1]
    assert report.ui and report.ui.export
    download = report.ui.export["download"]
    assert isinstance(download, dict)
    url = download["download_url"]
    assert isinstance(url, str)
    assert TestClient(app).get(url).status_code == 404
    response = owner.get(url)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert response.content.rstrip().endswith(b"%%EOF")
    streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", response.content, re.DOTALL)
    text = b"\n".join(zlib.decompress(stream) for stream in streams)
    for expected in (
        b"2026-10-30",
        b"Matched DSS records: 7",
        b"Filters and coverage",
        b"7 of 7 matched register records counted",
        b"V1 states: OYO",
    ):
        assert expected in text


def test_standalone_report_requires_no_model(tmp_path: Path) -> None:
    settings = Settings(
        app_env="test",
        copilot_export_dir=str(tmp_path),
        copilot_export_signing_key=SecretStr("synthetic-signing-key-for-fixture-only"),
    )
    app = create_app(settings, asset_runner=SyntheticReportRunner())
    browser = TestClient(app)
    response = browser.post(
        "/api/v1/copilot/reports",
        json={"format": "xlsx", "aggregate": "count", "group_by": "region"},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["evidence"]["coverage"]["total"] == 7
    assert browser.get(result["ui"]["export"]["download"]["download_url"]).status_code == 200
    assert browser.post("/api/v1/copilot/chat", json={"message": "Help"}).status_code == 503

    disabled = create_app(
        settings.model_copy(update={"app_env": "production"}), asset_runner=SyntheticReportRunner()
    )
    response = TestClient(disabled).post(
        "/api/v1/copilot/reports", json={"format": "pdf", "aggregate": "count"}
    )
    assert response.status_code == 503


def test_executive_pdf_keeps_independent_condition_and_metering_coverage(tmp_path: Path) -> None:
    class ExecutiveRunner:
        def execute(self, spec: QuerySpec) -> list[dict[str, str | int]]:
            assert spec.aggregate == "count"
            if spec.group_by == "condition":
                values = {"good": 4, "bad": 1, "unknown": 2}
            else:
                assert spec.group_by == "feeder_pillar_metering"
                values = {"metered": 3, "unmetered": 1, "unknown": 3}
            return [
                {"group": name, "value": count, "_total": 7, "_used": 7, "_groups": 3}
                for name, count in values.items()
            ]

    settings = Settings(
        app_env="test",
        copilot_export_dir=str(tmp_path),
        copilot_export_signing_key=SecretStr("synthetic-signing-key-for-fixture-only"),
    )
    browser = TestClient(create_app(settings, asset_runner=ExecutiveRunner()))
    result = browser.post(
        "/api/v1/copilot/reports",
        json={"format": "pdf", "template": "condition_metering"},
    )
    assert result.status_code == 200
    report = result.json()
    metrics = report["data"]["aggregates"]
    assert metrics["condition"]["coverage"]["used"] == 5
    assert metrics["feeder_pillar_metering"]["coverage"]["used"] == 4
    assert report["data"]["total_matches"] == 7
    response = browser.get(report["ui"]["export"]["download"]["download_url"])
    assert response.status_code == 200
    streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", response.content, re.DOTALL)
    text = b"\n".join(zlib.decompress(stream) for stream in streams)
    assert b"Equipment condition" in text and b"Feeder pillar metering" in text
    assert b"Classified records: 5 of 7" in text and b"Classified records: 4 of 7" in text


def test_pdf_embeds_sanitized_snapshot_and_demo_warning(tmp_path: Path) -> None:
    settings = Settings(
        app_env="test",
        copilot_export_dir=str(tmp_path),
        copilot_export_signing_key=SecretStr("synthetic-signing-key-for-fixture-only"),
    )
    client = TestClient(create_app(settings, asset_runner=SyntheticReportRunner()))
    image = io.BytesIO()
    Image.new("RGB", (32, 16), "navy").save(image, format="PNG")
    body = {
        "format": "pdf",
        "aggregate": "count",
        "group_by": "region",
        "map_snapshot": {
            "png_base64": base64.b64encode(image.getvalue()).decode("ascii"),
            "includes_demo": True,
        },
    }
    response = client.post("/api/v1/copilot/reports", json=body)
    assert response.status_code == 200
    export = response.json()["ui"]["export"]
    assert export["includes_map_snapshot"] is True
    pdf = client.get(export["download"]["download_url"])
    assert pdf.status_code == 200 and b"/Subtype /Image" in pdf.content
    streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", pdf.content, re.DOTALL)
    text = b"\n".join(zlib.decompress(stream) for stream in streams)
    assert b"Map snapshot" in text and b"DEMO DATA" in text
    for invalid in (
        {**body, "format": "xlsx"},
        {**body, "map_snapshot": {"png_base64": "bm90IGEgcG5n", "includes_demo": False}},
    ):
        assert client.post("/api/v1/copilot/reports", json=invalid).status_code == 422
