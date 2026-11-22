"""Synthetic fixture schema and known-defect tests."""

from pathlib import Path

import polars as pl
import yaml

from app.ingest.pipeline import prepare_rows

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


def test_fixture_has_full_schema_and_known_defects() -> None:
    fixture_path = REPOSITORY_ROOT / "data" / "fixtures" / "dss_synthetic.csv"
    map_path = REPOSITORY_ROOT / "apps" / "api" / "app" / "ingest" / "column_map.yaml"
    payload = yaml.safe_load(map_path.read_text(encoding="utf-8"))
    expected_headers = [column["raw_header"] for column in payload["sheets"][0]["columns"]]
    frame = pl.read_csv(fixture_path, infer_schema_length=None)

    assert frame.shape == (300, 77)
    assert frame.columns == expected_headers

    prepared = prepare_rows(frame)
    rule_counts: dict[str, int] = {}
    for row in prepared:
        for issue in row.issues:
            rule_counts[issue.rule_id] = rule_counts.get(issue.rule_id, 0) + 1

    assert rule_counts["duplicate_asset_id"] == 10
    assert rule_counts["missing_mandatory"] == 3
    assert rule_counts["coordinate_zero"] == 5
    assert rule_counts["coordinate_swapped"] == 5
    assert rule_counts["condition_shifted_entry"] == 1
    assert rule_counts["voltage_unknown"] == 1
