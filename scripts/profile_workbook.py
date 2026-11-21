"""Profile workbook structure without emitting row-level source values."""

from __future__ import annotations

import argparse
import hashlib
import logging
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Final

import polars as pl
import yaml
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

LOGGER = logging.getLogger("ibedc.profile_workbook")

DEFAULT_PLACEHOLDERS: Final = frozenset(
    {
        "n/a",
        "na",
        "-",
        "--",
        "null",
        "nul",
        "nil",
        "nill",
        "not available",
        "unknown",
        "not known",
        "not yet",
    }
)
NOT_APPLICABLE_TOKENS: Final = frozenset({"not applicable"})
_BOOLEAN_TOKENS: Final = frozenset({"true", "false", "yes", "no", "y", "n"})
_DATE_FORMATS: Final = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%m/%d/%Y",
    "%Y/%m/%d",
)
_NON_ALPHANUMERIC = re.compile(r"[^a-z0-9]+")
_MULTIPLE_UNDERSCORES = re.compile(r"_+")
_INTEGER_TEXT = re.compile(r"^[+-]?\d+$")
_DECIMAL_TEXT = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")
_PERCENT_TEXT = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)\s*%$")
_IDENTIFIER_TEXT = re.compile(r"^[A-Za-z0-9]+(?:[-_/][A-Za-z0-9]+)+$")
_COORDINATE_TEXT = re.compile(r"^[+-]?\d{1,3}\.\d{3,}$")
CANONICAL_NAME_OVERRIDES: Final = {
    "Longtitude": "longitude",
    "X_image": "image_x",
    "Y_image": "image_y",
    "Capture_DateTime": "capture_datetime",
    "Synced_DateTime": "synced_datetime",
    "Queried_Date": "queried_date",
    "Queried_Comment": "queried_comment",
    "DSS_Catridge": "dss_cartridge",
    "DSS_Impedence": "dss_impedance",
    "DSS_country_of_Manufacture": "dss_country_of_manufacture",
    "DSS_Is_Tranformer_leaking_Oil": "dss_is_transformer_leaking_oil",
    "DSS_Cus_Profile": "dss_customer_profile",
    "DSS_Fp_with_meter": "dss_feeder_pillar_with_meter",
    "Bhub_id": "business_hub_id",
    "Bhub_Name": "business_hub_name",
    "DSS_MeterNo": "dss_meter_number",
    "DSS_Local_Govt": "dss_local_government",
}
APPROVED_COLUMN_RULES: Final[dict[str, dict[str, Any]]] = {
    "Left": {"zero_is_missing": True, "analytics_excluded": True},
    "Top": {"zero_is_missing": True, "analytics_excluded": True},
    "X_image": {"zero_is_missing": True, "analytics_excluded": True},
    "Y_image": {"zero_is_missing": True, "analytics_excluded": True},
    "Capture_DateTime": {
        "analytics_excluded": True,
        "business_definition": "Time-of-day fraction with lost date; not a usable timestamp.",
    },
    "Synced_DateTime": {
        "analytics_excluded": True,
        "business_definition": "Time-of-day fraction with lost date; not a usable timestamp.",
    },
    "Queried": {"analytics_excluded": True, "field_role": "workflow"},
    "Queried_Date": {"analytics_excluded": True, "field_role": "workflow"},
    "Queried_Comment": {"analytics_excluded": True, "field_role": "workflow"},
    "Queried_By": {"analytics_excluded": True, "field_role": "workflow"},
    "Verified": {"analytics_excluded": True, "field_role": "workflow"},
    "Verified_DateTime": {"analytics_excluded": True, "field_role": "workflow"},
    "Verified_By": {"analytics_excluded": True, "field_role": "workflow"},
    "DSS_Parent": {
        "analytics_excluded": True,
        "business_definition": "Raw external reference; not valid for joins or hierarchy.",
    },
    "DSS_Owner": {
        "ui_label": "Owner/site label (as recorded)",
        "analytics_excluded": True,
        "business_definition": "Operational or location label pending IBEDC confirmation.",
    },
    "DSS_Rating": {
        "unit": "probable_MVA_pending_confirmation",
        "business_definition": "Transformer nameplate rating; unit requires IBEDC confirmation.",
    },
    "DSS_Condition": {
        "allowed_values": ["good", "bad", "unknown"],
        "normalization": {
            "good": ["GOOD", "OK", "OKAY", "GOD"],
            "bad": ["BAD"],
            "fallback": "unknown",
        },
    },
    "DSS_Voltage_Ratio": {
        "allowed_values": ["11_kv", "33_kv", "unknown"],
        "normalization": "parse leading high-side number; ignore low-side unit typos",
        "cross_check": "Asset Type",
    },
    "DSS_Oil_Temp": {"field_role": "status", "unit": None},
    "DSS_Winding_Temp": {"field_role": "status", "unit": None},
    "DSS_Manufacture_Year": {"zero_is_missing": True},
    "DSS_Installation_Year": {"zero_is_missing": True},
    "DSS_Percentage_Loading": {
        "type": "decimal",
        "analytics_excluded": True,
        "business_definition": "Unreliable due to approximately 99% missing coverage.",
    },
    "DSS_No_Load_Loss": {"zero_is_missing": True, "unit": None},
    "DSS_Load_Loss": {"zero_is_missing": True, "unit": None},
    "DSS_Impedence": {"zero_is_missing": True, "unit": None},
    "DSS_Low_Voltage_Cable_Size": {
        "parse_components": ["size_mm2", "core_count"],
        "raw_preserved": True,
    },
    "DSS_Number_of_HV_Fuse": {"type": "integer", "zero_is_missing": False},
    "DSS_Red_line": {"zero_is_missing": False, "unit": None},
    "DSS_Yellow_line": {"zero_is_missing": False, "unit": None},
    "DSS_Blue_line": {"zero_is_missing": False, "unit": None},
    "DSS_Neutral_line": {"zero_is_missing": False, "unit": None},
    "DSS_Percent": {"unit": None},
    "DSS_Omage": {
        "unit": "probable_ohm_pending_confirmation",
        "business_definition": "Probably earth resistance; retain source spelling until confirmed.",
    },
    "DSS_Fp_with_meter": {
        "ui_label": "Feeder pillar metered",
        "allowed_values": ["metered", "unmetered", "unknown"],
        "normalization": {
            "metered": ["METERED"],
            "unmetered": ["UNMETERED", "NOT METERED"],
            "unknown": ["YES"],
        },
    },
    "Bhub_id": {
        "type": "string",
        "business_definition": "Business hub code as recorded; not guaranteed numeric.",
    },
    "Region": {"normalization": "uppercase and strip trailing REGION only"},
    "Status": {
        "allowed_values": ["active", "inactive"],
        "normalization": {
            "active": ["ACTIVE"],
            "inactive": ["INACTIVE", "IN-ACTIVE"],
        },
    },
    "DSS_MeterNo": {
        "business_definition": (
            "Meter number as recorded; does not override feeder-pillar metering."
        ),
    },
    "DSS_State": {
        "normalization": {"uppercase": True, "corrections": {"OSOGBO": "OSUN"}},
    },
    "Feeder_Name": {
        "business_definition": "Feeder display name; incomplete association when ID is missing.",
    },
    "Feeder_ID": {
        "business_definition": "Feeder association key; TMP prefix may indicate a survey ID.",
    },
}


@dataclass(frozen=True)
class ColumnProfile:
    """Aggregate metadata for one populated workbook header."""

    position: int
    raw_header: str
    canonical_name: str
    inferred_type: str
    row_count: int
    null_count: int
    placeholder_count: int
    usable_count: int
    distinct_count: int
    null_rate: float
    placeholder_rate: float
    missing_rate: float
    pattern_summary: str


@dataclass(frozen=True)
class SheetProfile:
    """Aggregate metadata for one worksheet."""

    sheet_name: str
    header_row: int
    source_row_count: int
    populated_row_count: int
    blank_row_count: int
    populated_header_count: int
    duplicate_headers: tuple[str, ...]
    columns: tuple[ColumnProfile, ...]


@dataclass(frozen=True)
class WorkbookProfile:
    """Aggregate profile for the complete workbook."""

    source_name: str
    source_size_bytes: int
    source_sha256: str
    sheets: tuple[SheetProfile, ...]


def canonicalize_header(raw_header: str) -> str:
    """Convert a source header into a conservative snake-case identifier."""

    normalized = unicodedata.normalize("NFKD", raw_header)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    canonical = _MULTIPLE_UNDERSCORES.sub("_", _NON_ALPHANUMERIC.sub("_", ascii_text)).strip("_")
    if not canonical:
        canonical = "unnamed_field"
    if canonical[0].isdigit():
        canonical = f"field_{canonical}"
    return canonical


def unique_canonical_names(headers: Sequence[str]) -> list[str]:
    """Return deterministic canonical names with collision suffixes."""

    seen: Counter[str] = Counter()
    names: list[str] = []
    for header in headers:
        base_name = CANONICAL_NAME_OVERRIDES.get(header, canonicalize_header(header))
        seen[base_name] += 1
        suffix = f"_{seen[base_name]}" if seen[base_name] > 1 else ""
        names.append(f"{base_name}{suffix}")
    return names


def _display_text(value: object) -> str:
    return str(value).strip()


def _is_null(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _is_placeholder(value: object, placeholders: frozenset[str]) -> bool:
    return isinstance(value, str) and value.strip().casefold() in placeholders


def _numeric_value(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        number = float(value)
        return number if math.isfinite(number) else None
    if not isinstance(value, str):
        return None
    text = value.strip().replace(",", "")
    if _PERCENT_TEXT.fullmatch(text):
        text = text.rstrip("%").strip()
    if not _DECIMAL_TEXT.fullmatch(text) and not _INTEGER_TEXT.fullmatch(text):
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _date_value(value: object) -> date | datetime | None:
    if isinstance(value, datetime | date) and not isinstance(value, time):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    for date_format in _DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format)
        except ValueError:
            continue
    return None


def infer_type(values: Sequence[object]) -> str:
    """Infer a draft canonical type from usable aggregate observations."""

    if not values:
        return "unknown"

    bool_count = sum(
        isinstance(value, bool)
        or (isinstance(value, str) and value.strip().casefold() in _BOOLEAN_TOKENS)
        for value in values
    )
    if bool_count == len(values):
        return "boolean"

    date_values = [_date_value(value) for value in values]
    date_count = sum(value is not None for value in date_values)
    if date_count / len(values) >= 0.95:
        has_time = any(
            isinstance(value, datetime) and value.time() != time.min
            for value in date_values
            if value is not None
        )
        return "datetime" if has_time else "date"

    numeric_values = [_numeric_value(value) for value in values]
    numeric_count = sum(value is not None for value in numeric_values)
    if numeric_count / len(values) >= 0.95:
        usable_numbers = [value for value in numeric_values if value is not None]
        return "integer" if all(value.is_integer() for value in usable_numbers) else "decimal"

    return "string"


def _pattern_name(value: object) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, datetime):
        return "datetime"
    if isinstance(value, date):
        return "date"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "decimal"

    text = _display_text(value)
    folded = text.casefold()
    if folded in _BOOLEAN_TOKENS:
        return "boolean_token"
    if _PERCENT_TEXT.fullmatch(text):
        return "percent_text"
    if _INTEGER_TEXT.fullmatch(text):
        return "integer_text"
    if _DECIMAL_TEXT.fullmatch(text):
        return "coordinate_text" if _COORDINATE_TEXT.fullmatch(text) else "decimal_text"
    if _IDENTIFIER_TEXT.fullmatch(text):
        return "identifier_like"
    if text.isalpha():
        return "alphabetic_text"
    if text.isalnum():
        return "alphanumeric_text"
    return "free_text"


def _pattern_summary(values: Sequence[object]) -> str:
    if not values:
        return "no usable values"
    counts = Counter(_pattern_name(value) for value in values)
    total = len(values)
    top_patterns = counts.most_common(3)
    return ", ".join(f"{name} {count / total:.1%}" for name, count in top_patterns)


def _distinct_count(values: Sequence[object]) -> int:
    normalized = [
        value.isoformat()
        if isinstance(value, datetime | date | time)
        else _display_text(value).casefold()
        for value in values
    ]
    return pl.Series("value", normalized, dtype=pl.String).n_unique()


def _find_header_row(worksheet: Worksheet, scan_rows: int = 20) -> int:
    """Select the early row with the most populated cells as the header row."""

    best_row = 1
    best_count = -1
    for row_number, row in enumerate(
        worksheet.iter_rows(min_row=1, max_row=min(scan_rows, worksheet.max_row), values_only=True),
        start=1,
    ):
        populated = sum(not _is_null(value) for value in row)
        if populated > best_count:
            best_count = populated
            best_row = row_number
    return best_row


def _header_cells(worksheet: Worksheet, header_row: int) -> list[tuple[int, str]]:
    row = next(
        worksheet.iter_rows(min_row=header_row, max_row=header_row, values_only=True),
        (),
    )
    headers: list[tuple[int, str]] = []
    for position, value in enumerate(row, start=1):
        if _is_null(value):
            continue
        headers.append((position, _display_text(value)))
    return headers


def profile_sheet(
    worksheet: Worksheet,
    *,
    header_row: int | None = None,
    placeholders: frozenset[str] = DEFAULT_PLACEHOLDERS,
) -> SheetProfile:
    """Profile one worksheet using aggregates only."""

    resolved_header_row = header_row or _find_header_row(worksheet)
    header_cells = _header_cells(worksheet, resolved_header_row)
    raw_headers = [header for _, header in header_cells]
    canonical_names = unique_canonical_names(raw_headers)
    duplicate_headers = tuple(
        sorted(header for header, count in Counter(raw_headers).items() if count > 1)
    )
    values_by_column: list[list[object]] = [[] for _ in header_cells]
    source_row_count = 0
    populated_row_count = 0

    for row in worksheet.iter_rows(min_row=resolved_header_row + 1, values_only=True):
        source_row_count += 1
        selected_values = [
            row[position - 1] if position - 1 < len(row) else None for position, _ in header_cells
        ]
        if any(not _is_null(value) for value in selected_values):
            populated_row_count += 1
        for values, value in zip(values_by_column, selected_values, strict=True):
            values.append(value)

    columns: list[ColumnProfile] = []
    for (position, raw_header), canonical_name, values in zip(
        header_cells,
        canonical_names,
        values_by_column,
        strict=True,
    ):
        null_count = sum(_is_null(value) for value in values)
        placeholder_count = sum(
            _is_placeholder(value, placeholders) for value in values if not _is_null(value)
        )
        usable_values = [
            value
            for value in values
            if not _is_null(value) and not _is_placeholder(value, placeholders)
        ]
        denominator = len(values)
        usable_count = len(usable_values)
        columns.append(
            ColumnProfile(
                position=position,
                raw_header=raw_header,
                canonical_name=canonical_name,
                inferred_type=infer_type(usable_values),
                row_count=denominator,
                null_count=null_count,
                placeholder_count=placeholder_count,
                usable_count=usable_count,
                distinct_count=_distinct_count(usable_values),
                null_rate=null_count / denominator if denominator else 0.0,
                placeholder_rate=placeholder_count / denominator if denominator else 0.0,
                missing_rate=(null_count + placeholder_count) / denominator if denominator else 0.0,
                pattern_summary=_pattern_summary(usable_values),
            )
        )

    return SheetProfile(
        sheet_name=worksheet.title,
        header_row=resolved_header_row,
        source_row_count=source_row_count,
        populated_row_count=populated_row_count,
        blank_row_count=source_row_count - populated_row_count,
        populated_header_count=len(header_cells),
        duplicate_headers=duplicate_headers,
        columns=tuple(columns),
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def profile_workbook(
    source_path: Path,
    *,
    header_row: int | None = None,
    placeholders: frozenset[str] = DEFAULT_PLACEHOLDERS,
) -> WorkbookProfile:
    """Profile every worksheet without retaining source rows in the result."""

    workbook = load_workbook(source_path, read_only=True, data_only=True)
    try:
        sheets = tuple(
            profile_sheet(
                worksheet,
                header_row=header_row,
                placeholders=placeholders,
            )
            for worksheet in workbook.worksheets
        )
    finally:
        workbook.close()
    return WorkbookProfile(
        source_name=source_path.name,
        source_size_bytes=source_path.stat().st_size,
        source_sha256=_sha256(source_path),
        sheets=sheets,
    )


def _escape_markdown(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def render_data_dictionary(profile: WorkbookProfile) -> str:
    """Render a privacy-safe Markdown data dictionary."""

    lines = [
        "# Data dictionary",
        "",
        (
            "Status: Profile and column semantics approved for Phase 1 ingest on 21 November "
            "2026. Units explicitly marked pending still require IBEDC confirmation."
        ),
        "",
        f"Source snapshot: `{profile.source_name}`.",
        "",
        (
            "Rates use physical data rows as the denominator. Nulls are empty or "
            "whitespace-only cells."
        ),
        (
            "Placeholder rates use the approved missing tokens documented in "
            "`docs/data-quality-rules.md`. Distinct counts exclude nulls/placeholders and "
            "compare trimmed values case-insensitively. Pattern summaries contain no source "
            "values."
        ),
        "",
    ]
    for sheet in profile.sheets:
        lines.extend(
            [
                f"## Sheet: {_escape_markdown(sheet.sheet_name)}",
                "",
                f"- Detected header row: {sheet.header_row}",
                f"- Physical rows after header: {sheet.source_row_count:,}",
                f"- Populated rows: {sheet.populated_row_count:,}",
                f"- Blank rows: {sheet.blank_row_count:,}",
                f"- Populated headers: {sheet.populated_header_count}",
                f"- Duplicate raw headers: {len(sheet.duplicate_headers)}",
                "",
                (
                    "| # | Raw header | Proposed canonical name | Draft type | Null % | "
                    "Placeholder % | Missing % | Usable | Distinct | Value patterns |"
                ),
                "|---:|---|---|---|---:|---:|---:|---:|---:|---|",
            ]
        )
        for index, column in enumerate(sheet.columns, start=1):
            lines.append(
                "| "
                + " | ".join(
                    (
                        str(index),
                        _escape_markdown(column.raw_header),
                        f"`{column.canonical_name}`",
                        str(
                            APPROVED_COLUMN_RULES.get(column.raw_header, {}).get(
                                "type", column.inferred_type
                            )
                        ),
                        f"{column.null_rate:.2%}",
                        f"{column.placeholder_rate:.2%}",
                        f"{column.missing_rate:.2%}",
                        f"{column.usable_count:,}",
                        f"{column.distinct_count:,}",
                        column.pattern_summary,
                    )
                )
                + " |"
            )
        lines.append("")
    lines.extend(
        [
            "## Approved interpretation rules",
            "",
            "- Operational hierarchy: Region → Business Hub → Feeder → DSS.",
            "- State is an independent geographic attribute and filter, not Region's parent.",
            "- V1 exposure is limited to Oyo, Ogun, and Kwara; all states remain staged.",
            "- Feeder-pillar metering is not customer metering.",
            (
                "- Loading, workflow fields, survey-canvas coordinates, and incomplete "
                "timestamps are excluded from analytics."
            ),
            "- Raw source values are preserved alongside cleaned values.",
            "",
        ]
    )
    return "\n".join(lines)


def column_map_payload(profile: WorkbookProfile) -> dict[str, Any]:
    """Build the approved mapping payload without observed source values."""

    return {
        "version": 1,
        "status": "approved_for_phase_1_ingest",
        "source_snapshot": profile.source_name,
        "raw_values_preserved": True,
        "default_placeholders": [
            "",
            "whitespace",
            "N/A",
            "NA",
            "-",
            "--",
            "NULL",
            "NUL",
            "NIL",
            "NILL",
            "NOT AVAILABLE",
            "UNKNOWN",
            "NOT KNOWN",
            "NOT YET",
        ],
        "not_applicable_tokens": ["NOT APPLICABLE"],
        "geographic_scope": {
            "v1_states": ["OYO", "OGUN", "KWARA"],
            "all_states_retained_in_staging": True,
        },
        "operational_hierarchy": ["region", "business_hub", "feeder", "dss"],
        "state_role": "independent_geographic_attribute_and_filter",
        "sheets": [
            {
                "sheet_name": sheet.sheet_name,
                "header_row": sheet.header_row,
                "source_row_count": sheet.source_row_count,
                "populated_header_count": sheet.populated_header_count,
                "columns": [_column_map_entry(column) for column in sheet.columns],
            }
            for sheet in profile.sheets
        ],
    }


def _column_map_entry(column: ColumnProfile) -> dict[str, Any]:
    """Merge the aggregate profile with owner-approved field rules."""

    approved = APPROVED_COLUMN_RULES.get(column.raw_header, {})
    return {
        "raw_header": column.raw_header,
        "canonical_name": column.canonical_name,
        "type": approved.get("type", column.inferred_type),
        "nullable": column.missing_rate > 0,
        "placeholder_rule": "default",
        "raw_preserved": True,
        "allowed_values": approved.get("allowed_values", "unrestricted"),
        "business_definition": approved.get("business_definition", "source field as recorded"),
        "profile": {
            key: value
            for key, value in asdict(column).items()
            if key
            in {
                "position",
                "row_count",
                "null_count",
                "placeholder_count",
                "usable_count",
                "distinct_count",
                "null_rate",
                "placeholder_rate",
                "missing_rate",
                "pattern_summary",
            }
        },
        **{
            key: value
            for key, value in approved.items()
            if key not in {"type", "allowed_values", "business_definition"}
        },
    }


def write_profile_outputs(
    profile: WorkbookProfile,
    dictionary_path: Path,
    column_map_path: Path,
) -> None:
    """Write the generated dictionary and draft mapping."""

    dictionary_path.parent.mkdir(parents=True, exist_ok=True)
    column_map_path.parent.mkdir(parents=True, exist_ok=True)
    dictionary_path.write_text(render_data_dictionary(profile), encoding="utf-8")
    column_map_path.write_text(
        yaml.safe_dump(
            column_map_payload(profile),
            sort_keys=False,
            allow_unicode=True,
            width=100,
        ),
        encoding="utf-8",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path, help="private source workbook")
    parser.add_argument(
        "--dictionary",
        type=Path,
        default=Path("docs/data-dictionary.md"),
        help="generated Markdown destination",
    )
    parser.add_argument(
        "--column-map",
        type=Path,
        default=Path("apps/api/app/ingest/column_map.yaml"),
        help="draft YAML mapping destination",
    )
    parser.add_argument(
        "--header-row",
        type=int,
        default=None,
        help="one-based header row override applied to every sheet",
    )
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    """Profile a workbook and log only aggregate completion metadata."""

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = _build_parser().parse_args(argv)
    source_path = args.file.resolve()
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    profile = profile_workbook(source_path, header_row=args.header_row)
    write_profile_outputs(profile, args.dictionary, args.column_map)
    LOGGER.info(
        "profile_complete sheets=%d rows=%d headers=%d",
        len(profile.sheets),
        sum(sheet.source_row_count for sheet in profile.sheets),
        sum(sheet.populated_header_count for sheet in profile.sheets),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
