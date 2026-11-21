"""Privacy-safe workbook profiler tests using temporary synthetic data."""

from pathlib import Path

import yaml
from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet
from scripts.profile_workbook import (
    canonicalize_header,
    column_map_payload,
    profile_workbook,
    render_data_dictionary,
    unique_canonical_names,
)


def _synthetic_workbook(path: Path) -> None:
    workbook = Workbook()
    sheet = workbook.active
    assert isinstance(sheet, Worksheet)
    sheet.title = "Synthetic assets"
    sheet.append(["DSS Name", "Loading %", "Operating Status", "Survey Date"])
    sheet.append(["Synthetic Alpha", 45.5, "Active", "2026-10-01"])
    sheet.append(["Synthetic Beta", "N/A", "Inactive", "01/10/2026"])
    sheet.append([None, "--", "Active", None])
    sheet.append(["  ", 0, "NA", "2026-10-03"])
    workbook.save(path)


def test_canonical_names_are_stable_and_unique() -> None:
    assert canonicalize_header("11 kV Feeder / Name") == "field_11_kv_feeder_name"
    assert unique_canonical_names(["DSS Name", "DSS-Name", "DSS Name"]) == [
        "dss_name",
        "dss_name_2",
        "dss_name_3",
    ]
    assert unique_canonical_names(["Longtitude", "Bhub_Name"]) == [
        "longitude",
        "business_hub_name",
    ]


def test_profile_counts_nulls_placeholders_and_types(tmp_path: Path) -> None:
    workbook_path = tmp_path / "synthetic-profile.xlsx"
    _synthetic_workbook(workbook_path)

    profile = profile_workbook(workbook_path)
    sheet = profile.sheets[0]
    columns = {column.raw_header: column for column in sheet.columns}

    assert sheet.header_row == 1
    assert sheet.source_row_count == 4
    assert sheet.populated_header_count == 4
    assert columns["DSS Name"].null_count == 2
    assert columns["DSS Name"].placeholder_count == 0
    assert columns["Loading %"].placeholder_count == 2
    assert columns["Loading %"].inferred_type == "decimal"
    assert columns["Operating Status"].placeholder_count == 1
    assert columns["Survey Date"].inferred_type == "date"


def test_outputs_exclude_source_values(tmp_path: Path) -> None:
    workbook_path = tmp_path / "synthetic-profile.xlsx"
    _synthetic_workbook(workbook_path)

    profile = profile_workbook(workbook_path)
    dictionary = render_data_dictionary(profile)
    payload = column_map_payload(profile)
    serialized_map = yaml.safe_dump(payload)

    assert "Synthetic Alpha" not in dictionary
    assert "Synthetic Beta" not in dictionary
    assert "Synthetic Alpha" not in serialized_map
    assert "Synthetic Beta" not in serialized_map
    assert "status: approved_for_phase_1_ingest" in serialized_map
    assert "raw_values_preserved: true" in serialized_map
