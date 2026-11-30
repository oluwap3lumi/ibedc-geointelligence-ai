"""Fixtures-only PostGIS integration test for migration and ingest idempotency."""

import csv
import os
from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, func, select
from sqlalchemy import event as sqlalchemy_event
from sqlalchemy.orm import Session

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
from app.db.models import AssetDss, StagingDssRaw
from app.ingest.pipeline import ingest_workbook
from app.services.assets import AssetFilters, MapBounds, map_assets, measure_distance, nearby_assets

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


def _fixture_workbook(destination: Path) -> None:
    fixture = REPOSITORY_ROOT / "data" / "fixtures" / "dss_synthetic.csv"
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet("TECHNICAL DATA")
    with fixture.open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream):
            sheet.append(row)
    workbook.save(destination)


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
    finally:
        reader_engine.dispose()
        engine.dispose()

    assert first.reused is False
    assert second.reused is True
    assert first.batch_id == second.batch_id
    assert first.staged_count == first.cleaned_count == 300
    assert staged == cleaned == 300
