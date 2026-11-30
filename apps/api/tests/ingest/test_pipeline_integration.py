"""Fixtures-only PostGIS integration test for migration and ingest idempotency."""

import csv
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from pydantic import SecretStr
from sqlalchemy import create_engine, func, select, text
from sqlalchemy import event as sqlalchemy_event
from sqlalchemy.orm import Session

from app.ai.envelopes import FinalMessage
from app.ai.llm import FakeLLMClient, FunctionCall, ModelReply
from app.ai.query_builder import (
    PointOrigin,
    Predicate,
    ProximitySpec,
    QuerySpec,
    ReadOnlyQueryRunner,
)
from app.ai.tools.asset_query import run_asset_query
from app.ai.tools.data_quality_inspector import run_data_quality_inspector
from app.ai.tools.gis_map_filter import run_gis_map_filter
from app.core.config import Settings
from app.db.models import AssetDss, DataQualityIssue, StagingDssRaw
from app.ingest.pipeline import ingest_workbook
from app.main import create_app
from app.services.assets import AssetFilters, MapBounds, map_assets, measure_distance, nearby_assets
from app.services.kpis import KpiFilters, get_kpis

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


def _fixture_workbook(destination: Path) -> None:
    fixture = REPOSITORY_ROOT / "data" / "fixtures" / "dss_synthetic.csv"
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet("TECHNICAL DATA")
    with fixture.open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream):
            sheet.append(row)
    workbook.save(destination)


def _assert_golden_prompts(
    session: Session, runner: ReadOnlyQueryRunner, settings: Settings, tmp_path: Path
) -> None:
    def eq(field: str, value: str) -> dict[str, object]:
        return {"field": field, "operator": "eq", "values": [value]}

    cases: list[tuple[str, str, dict[str, object]]] = [
        (
            "Show all inactive distribution substations in Ogun State.",
            "asset_query",
            {"filters": [eq("state", "OGUN"), eq("status", "inactive")]},
        ),
        (
            "Which feeders in Kwara have the highest number of unmetered DSS?",
            "asset_query",
            {
                "filters": [eq("state", "KWARA"), eq("feeder_pillar_metering", "unmetered")],
                "aggregate": "count",
                "group_by": "feeder_id",
            },
        ),
        (
            "Map all 11 kV distribution substations in Oyo with bad equipment conditions.",
            "gis_map_filter",
            {"filters": [eq("state", "OYO"), eq("condition", "bad"), eq("voltage_level", "11_kv")]},
        ),
        (
            "Compare installed transformer capacity across Oyo, Ogun and Kwara.",
            "chart_generator",
            {"chart_type": "bar", "group_by": "state", "aggregate": "sum_recorded_rating"},
        ),
        (
            "Identify DSS records with invalid coordinates, duplicate IDs or "
            "missing technical information.",
            "data_quality_inspector",
            {"check": "register_integrity"},
        ),
        (
            "Generate an executive PDF report on transformer conditions and metering "
            "coverage across the three states.",
            "report_builder",
            {"format": "pdf", "template": "condition_metering"},
        ),
    ]
    proxy = FakeLLMClient(
        [
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name=tool,
                        call_id=f"golden-{index}",
                        arguments=json.dumps(args),
                    )
                ],
            )
            for index, (_, tool, args) in enumerate(cases)
        ]
    )
    app = create_app(
        settings.model_copy(
            update={
                "copilot_export_dir": str(tmp_path / "exports"),
                "copilot_export_signing_key": SecretStr("synthetic-signing-key-for-golden-tests"),
            }
        ),
        llm_client=proxy,
        asset_runner=runner,
        map_runner=runner,
        proximity_runner=runner,
        quality_runner=runner,
    )
    browser = TestClient(app)
    results = []
    for prompt, tool, _ in cases:
        response = browser.post("/api/v1/copilot/chat", json={"message": prompt})
        assert response.status_code == 200
        final = response.text.split("event: final\ndata: ", 1)[1].splitlines()[0]
        answer = FinalMessage.model_validate_json(final)
        envelope = answer.envelopes[-1]
        assert envelope.tool == tool
        assert envelope.summary in answer.text and envelope.evidence.coverage.note in answer.text
        results.append(envelope)

    listing, feeders, mapped, chart, quality, report = results
    scope = AssetDss.state.in_(settings.v1_states)
    ogun = session.scalars(
        select(AssetDss.id)
        .where(AssetDss.state == "OGUN", AssetDss.status == "inactive")
        .order_by(AssetDss.id)
    ).all()
    assert listing.data.total_matches == len(ogun)
    assert listing.evidence.record_ids == list(ogun[:50])
    feeder_counts = session.execute(
        select(AssetDss.feeder_id, func.count())
        .where(AssetDss.state == "KWARA", AssetDss.feeder_pillar_metering == "unmetered")
        .group_by(AssetDss.feeder_id)
    ).all()
    actual = (feeders.data.aggregates or {}).get("groups")
    assert isinstance(actual, list)
    assert {item["group"]: item["value"] for item in actual if isinstance(item, dict)} == dict(
        (feeder, count) for feeder, count in feeder_counts
    )
    oyo = map_assets(
        session,
        AssetFilters(state="OYO", condition="bad", voltage_level="11_kv"),
        MapBounds(xmin=2.5, ymin=4, xmax=15, ymax=14),
        v1_states=settings.v1_states,
        limit=50,
    )
    assert mapped.evidence.coverage.used == oyo.metadata.mappable_matches
    assert mapped.evidence.record_ids == [feature.id for feature in oyo.features]
    assert chart.ui and chart.ui.chart_spec
    points = chart.ui.chart_spec["points"]
    assert isinstance(points, list)
    expected_ratings = {
        state: get_kpis(session, KpiFilters(states=(state,))).recorded_transformer_rating
        for state in settings.v1_states
    }
    from decimal import Decimal

    for point in points:
        assert isinstance(point, dict) and isinstance(point["label"], str)
        expected = expected_ratings[point["label"]]
        if expected.coverage.used:
            assert isinstance(point["value"], str)
            assert Decimal(point["value"]) == expected.total
        else:
            assert point["value"] is None
    issue = DataQualityIssue
    issue_rows = session.scalars(
        select(AssetDss.id)
        .join(
            issue,
            (issue.ingest_batch_id == AssetDss.ingest_batch_id)
            & (issue.source_row == AssetDss.source_row),
        )
        .where(
            scope,
            issue.rule_id.in_(
                (
                    "coordinate_invalid",
                    "coordinate_zero",
                    "coordinate_swapped",
                    "coordinate_out_of_bounds",
                    "duplicate_asset_id",
                    "missing_mandatory",
                )
            ),
        )
    ).all()
    assert quality.data.total_matches == len(set(issue_rows))
    assert (quality.data.aggregates or {})["issue_count"] == len(issue_rows)
    kpis = get_kpis(session, KpiFilters(states=settings.v1_states))
    assert report.data.total_matches == kpis.total_dss_records
    for name, expected_coverage in (
        ("condition", kpis.condition.coverage),
        ("feeder_pillar_metering", kpis.feeder_pillar_metering.coverage),
    ):
        metric = (report.data.aggregates or {})[name]
        assert isinstance(metric, dict)
        coverage = metric["coverage"]
        assert isinstance(coverage, dict)
        assert (coverage["used"], coverage["eligible"]) == (
            expected_coverage.used,
            expected_coverage.eligible,
        )
    assert report.ui and report.ui.export
    download = report.ui.export["download"]
    assert isinstance(download, dict) and isinstance(download["download_url"], str)
    pdf = browser.get(download["download_url"])
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
    proxy.replies.extend(
        [
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="asset_query",
                        call_id="outside",
                        arguments=json.dumps({"filters": [eq("state", "OSUN")]}),
                    )
                ],
            ),
            ModelReply(
                text="",
                calls=[
                    FunctionCall(
                        type="function_call",
                        name="delete_records",
                        call_id="write",
                        arguments="{}",
                    )
                ],
            ),
        ]
    )
    negatives = [
        ("Show DSS in Osun", "The V1 register covers OYO, OGUN, KWARA."),
        ("Delete these records", "couldn't determine"),
        ("Estimate transformer loading", "coverage is too sparse"),
        ("Which demo routes are real?", "illustrative"),
    ]
    for prompt, expected_text in negatives:
        response = browser.post("/api/v1/copilot/chat", json={"message": prompt})
        payload = response.text.split("event: final\ndata: ", 1)[1].splitlines()[0]
        final_answer = FinalMessage.model_validate_json(payload)
        assert expected_text in final_answer.text
        assert not final_answer.envelopes


@pytest.mark.skipif("TEST_DATABASE_URL" not in os.environ, reason="PostGIS test database required")
def test_synthetic_ingest_is_idempotent(tmp_path: Path) -> None:
    database_url = os.environ["TEST_DATABASE_URL"]
    engine = create_engine(database_url, pool_pre_ping=True)
    workbook_path = tmp_path / "synthetic.xlsx"
    _fixture_workbook(workbook_path)
    map_path = REPOSITORY_ROOT / "apps" / "api" / "app" / "ingest" / "column_map.yaml"

    first = ingest_workbook(engine, workbook_path, map_path)
    second = ingest_workbook(engine, workbook_path, map_path)
    with Session(engine) as session:
        staged = session.scalar(
            select(func.count())
            .select_from(StagingDssRaw)
            .where(StagingDssRaw.ingest_batch_id == first.batch_id)
        )
        cleaned = session.scalar(
            select(func.count())
            .select_from(AssetDss)
            .where(AssetDss.ingest_batch_id == first.batch_id)
        )
        bounds = MapBounds(xmin=2.5, ymin=4, xmax=15, ymax=14)
        filters = AssetFilters(state="OYO")
        scope = ("OYO", "OGUN", "KWARA")
        result = map_assets(session, filters, bounds, v1_states=scope, limit=1)
        expected_total = session.scalar(
            select(func.count()).select_from(AssetDss).where(AssetDss.state == "OYO")
        )
        expected_mappable = session.scalar(
            select(func.count())
            .select_from(AssetDss)
            .where(AssetDss.state == "OYO", AssetDss.geom.is_not(None))
        )
        assert expected_mappable is not None and expected_mappable > 1
        assert result.metadata.total_matches == expected_total
        assert result.metadata.viewport_matches == expected_mappable
        assert result.metadata.mappable_matches == expected_mappable
        assert result.metadata.truncated and result.metadata.returned_features == 1
        assert result.features[0].properties.state == "OYO"
        origin = result.features[0].geometry.coordinates
        nearby = nearby_assets(session, filters, scope, origin, 1)
        assert nearby.total >= 1
        assert any(
            row.row_id == result.features[0].id and row.distance_metres == 0 for row in nearby.rows
        )
        distance = measure_distance(session, (4, 7), (4, 8))
        assert distance.distance_metres == pytest.approx(110_600, abs=100)
    with engine.begin() as connection:
        provision = REPOSITORY_ROOT / "scripts" / "provision_copilot_reader.sql"
        connection.exec_driver_sql(provision.read_text(encoding="utf-8"))
    spec = QuerySpec(
        filters=[Predicate(field="state", operator="eq", values=["OYO"])], aggregate="count"
    )
    settings = Settings(app_env="test")
    with pytest.raises(PermissionError):
        ReadOnlyQueryRunner(engine, settings).execute(spec)

    reader_engine = create_engine(database_url)

    @sqlalchemy_event.listens_for(reader_engine, "connect")
    def use_fixture_reader(dbapi_connection: object, _record: object) -> None:
        # The fixture's admin connection assumes the restricted identity before any query.
        from psycopg import Connection

        assert isinstance(dbapi_connection, Connection)
        dbapi_connection.execute("SET SESSION AUTHORIZATION ibedc_copilot_reader")
        dbapi_connection.commit()

    try:
        runner = ReadOnlyQueryRunner(reader_engine, settings)
        assert runner.execute(spec) == [
            {"value": expected_total, "used": expected_total, "eligible": expected_total}
        ]
        assert len(runner.execute(QuerySpec(limit=1))) == 1
        assert len(runner.execute(QuerySpec())) == 50
        with reader_engine.connect() as connection:
            privileges = connection.execute(
                text("""
                SELECT
                    has_any_column_privilege(current_user, 'asset_dss', 'INSERT,UPDATE'),
                    has_table_privilege(current_user, 'asset_dss', 'DELETE,TRUNCATE'),
                    has_any_column_privilege(current_user, 'data_quality_issue', 'INSERT,UPDATE'),
                    has_table_privilege(current_user, 'data_quality_issue', 'DELETE,TRUNCATE'),
                    has_column_privilege(current_user, 'asset_dss', 'raw_record', 'SELECT')
            """)
            ).one()
            assert tuple(privileges) == (False, False, False, False, False)
        grouped = run_asset_query(
            '{"aggregate":"sum_recorded_rating","group_by":"state","limit":1}', runner, scope
        )
        assert grouped.data.total_matches > 1
        assert grouped.evidence.row_count == 1
        assert grouped.evidence.coverage.used <= grouped.evidence.coverage.total
        assert "Group output was capped." in grouped.warnings
        highlight = run_gis_map_filter(
            '{"filters":[{"field":"state","operator":"eq","values":["OYO"]}],"limit":1}',
            runner,
            scope,
        )
        assert highlight.data.total_matches == expected_total
        assert highlight.evidence.coverage.used == expected_mappable
        assert highlight.evidence.record_ids == [result.features[0].id]
        assert highlight.ui is not None and highlight.ui.map_action is not None
        assert highlight.ui.map_action["truncated"] is True
        assert highlight.ui.map_action["bounds"] is not None
        proximity = runner.proximity(
            ProximitySpec(
                origin=PointOrigin(kind="point", longitude=origin[0], latitude=origin[1]),
                radius_metres=1,
                filters=spec.filters,
            )
        )
        assert proximity.total_matches == nearby.total
        assert proximity.rows[0].distance_metres == 0
        assert proximity.eligible == expected_total
        quality = run_data_quality_inspector(
            '{"check":"invalid_coordinates","filters":[{"field":"state",'
            '"operator":"eq","values":["OYO"]}],"limit":1}',
            runner,
            scope,
        )
        assert expected_total is not None
        assert quality.data.total_matches == expected_total - expected_mappable
        assert quality.evidence.coverage.total == expected_total
        assert quality.evidence.row_count <= 1
        with Session(engine) as session:
            _assert_golden_prompts(session, runner, settings, tmp_path)
    finally:
        reader_engine.dispose()
        engine.dispose()

    assert first.reused is False
    assert second.reused is True
    assert first.batch_id == second.batch_id
    assert first.staged_count == first.cleaned_count == 300
    assert staged == cleaned == 300
