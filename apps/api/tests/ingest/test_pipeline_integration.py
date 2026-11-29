"""Fixtures-only PostGIS integration test for migration and ingest idempotency."""

import csv
import os
from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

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
    engine.dispose()

    assert first.reused is False
    assert second.reused is True
    assert first.batch_id == second.batch_id
    assert first.staged_count == first.cleaned_count == 300
    assert staged == cleaned == 300
