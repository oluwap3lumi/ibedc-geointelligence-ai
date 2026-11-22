"""Known-answer tests for approved normalization and validation rules."""

import polars as pl

from app.ingest.normalizer import (
    clean_text,
    normalize_condition,
    normalize_coordinates,
    normalize_metering,
    normalize_record,
    normalize_region,
    normalize_state,
    normalize_voltage,
)
from app.ingest.pipeline import prepare_rows


def _row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "Asset ID": "SYN-001",
        "Asset Type": "Distribution Sub Station 11KV_415V",
        "Latitude": 7.4,
        "Longtitude": 3.9,
        "DSS_Name": "Synthetic DSS",
        "DSS_Rating": 0.5,
        "DSS_Condition": "GOOD",
        "DSS_Voltage_Ratio": "11KV/415V",
        "DSS_Fp_with_meter": "METERED",
        "DSS_MeterNo": "NIL",
        "Bhub_id": "27A",
        "Bhub_Name": "SYNTHETIC HUB",
        "Region": "NEW OYO REGION",
        "Status": "ACTIVE",
        "DSS_State": "OYO",
        "Feeder_Name": "SYNTHETIC 11KV",
        "Feeder_ID": "SYN-FDR-1",
        "Feeder_Band": "A20H",
    }
    row.update(overrides)
    return row


def test_missing_and_not_applicable_are_distinct() -> None:
    for value in ("NUL", "NIL", "NILL", "NOT AVAILABLE", "UNKNOWN", "NOT YET", "-"):
        assert clean_text(value) is None
    assert clean_text("NOT APPLICABLE") == "not_applicable"


def test_approved_classifications() -> None:
    assert normalize_condition("OK") == "good"
    assert normalize_condition("GOD") == "good"
    assert normalize_condition("CONNECTED") == "unknown"
    assert normalize_metering("NOT METERED") == "unmetered"
    assert normalize_metering("YES") == "unknown"
    assert normalize_voltage("33/0.415") == "33_kv"
    assert normalize_voltage("11/0.400V") == "11_kv"


def test_state_region_and_coordinate_rules() -> None:
    assert normalize_state("Osogbo") == ("OSUN", True)
    assert normalize_region("new oyo region") == ("NEW OYO", True)
    latitude, longitude, geom, issues = normalize_coordinates(7.4, 3.9)
    assert (str(latitude), str(longitude)) == ("7.4", "3.9")
    assert geom == "SRID=4326;POINT(3.9 7.4)"
    assert issues == []

    assert normalize_coordinates(0, 0)[2] is None
    assert normalize_coordinates(20, 3.9)[3][0].rule_id == "coordinate_out_of_bounds"
    assert normalize_coordinates(3.9, 7.4)[3][0].rule_id == "coordinate_swapped"


def test_record_keeps_unknown_bucket_and_meter_conflict() -> None:
    asset, issues = normalize_record(
        _row(
            DSS_Condition="4-WAY FEEDER PILLAR",
            DSS_Fp_with_meter="UNMETERED",
            DSS_MeterNo="12345",
        )
    )
    assert asset.condition == "unknown"
    assert asset.feeder_pillar_metering == "unmetered"
    assert {issue.rule_id for issue in issues} >= {
        "condition_unknown",
        "condition_shifted_entry",
        "metering_number_conflict",
    }


def test_dataset_relationship_defects_are_reported() -> None:
    frame = pl.DataFrame(
        [
            _row(),
            _row(**{"Feeder_Name": "ALTERNATE NAME", "Bhub_Name": "OTHER HUB"}),
        ],
        strict=False,
    )
    rows = prepare_rows(frame)
    rule_ids = [{issue.rule_id for issue in row.issues} for row in rows]
    assert all("duplicate_asset_id" in rules for rules in rule_ids)
    assert all("feeder_id_name_conflict" in rules for rules in rule_ids)
    assert all("hub_mapping_conflict" in rules for rules in rule_ids)
