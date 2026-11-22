"""Owner-approved, deterministic DSS normalization and validation."""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Final

MISSING_TOKENS: Final = frozenset(
    {
        "",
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
NOT_APPLICABLE: Final = "not applicable"
V1_STATES: Final = frozenset({"OYO", "OGUN", "KWARA"})
NIGERIA_LATITUDE = (Decimal("4"), Decimal("14"))
NIGERIA_LONGITUDE = (Decimal("2.5"), Decimal("15"))
SHIFTED_CONDITION_VALUES: Final = frozenset({"IBR 11KV", "4-WAY FEEDER PILLAR"})
_LEADING_VOLTAGE = re.compile(r"^\s*(11|33)(?:\s*KV|\s*/)", re.IGNORECASE)


@dataclass(frozen=True)
class Issue:
    """One normalized data-quality finding."""

    rule_id: str
    severity: str
    field_name: str | None
    detail: str


@dataclass(frozen=True)
class NormalizedAsset:
    """Cleaned asset fields required by Phase 1 analytics."""

    asset_id: str | None
    asset_type: str | None
    dss_name: str | None
    dss_address: str | None
    owner_site_label: str | None
    rating_mva_unconfirmed: Decimal | None
    status: str | None
    condition: str
    feeder_pillar_metering: str
    meter_number: str | None
    voltage_level: str
    voltage_ratio_raw: str | None
    state: str | None
    region: str | None
    business_hub_id: str | None
    business_hub_name: str | None
    feeder_id: str | None
    feeder_name: str | None
    feeder_band: str | None
    raw_latitude: str | None
    raw_longitude: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    geom: str | None
    is_v1_scope: bool

    def as_dict(self) -> dict[str, Any]:
        """Return SQLAlchemy-ready values."""

        return asdict(self)


def clean_text(value: object) -> str | None:
    """Normalize missing tokens while retaining not-applicable as a real answer."""

    if value is None:
        return None
    text = str(value).strip()
    if text.casefold() in MISSING_TOKENS:
        return None
    if text.casefold() == NOT_APPLICABLE:
        return "not_applicable"
    return text


def clean_decimal(value: object, *, zero_is_missing: bool = False) -> Decimal | None:
    """Parse a finite decimal after applying approved missing and zero rules."""

    text = clean_text(value)
    if text is None or text == "not_applicable":
        return None
    try:
        number = Decimal(text.replace(",", "").rstrip("%").strip())
    except InvalidOperation:
        return None
    if not number.is_finite() or (zero_is_missing and number == 0):
        return None
    return number


def normalize_status(value: object) -> str | None:
    """Normalize approved operating-status values."""

    text = clean_text(value)
    if text is None:
        return None
    normalized = text.upper()
    if normalized == "ACTIVE":
        return "active"
    if normalized in {"INACTIVE", "IN-ACTIVE"}:
        return "inactive"
    return None


def normalize_condition(value: object) -> str:
    """Normalize condition to good, bad, or the mandatory unknown bucket."""

    text = clean_text(value)
    if text is None:
        return "unknown"
    normalized = text.upper()
    if normalized in {"GOOD", "OK", "OKAY", "GOD"}:
        return "good"
    if normalized == "BAD":
        return "bad"
    return "unknown"


def normalize_metering(value: object) -> str:
    """Normalize feeder-pillar—not customer—metering status."""

    text = clean_text(value)
    if text is None:
        return "unknown"
    normalized = text.upper()
    if normalized == "METERED":
        return "metered"
    if normalized in {"UNMETERED", "NOT METERED"}:
        return "unmetered"
    return "unknown"


def normalize_voltage(value: object) -> str:
    """Parse the high-side voltage and ignore low-side unit mistakes."""

    text = clean_text(value)
    if text is None:
        return "unknown"
    match = _LEADING_VOLTAGE.match(text)
    return f"{match.group(1)}_kv" if match else "unknown"


def voltage_from_asset_type(value: object) -> str:
    """Extract 11/33 kV from asset type for consistency checking only."""

    text = clean_text(value)
    if text is None:
        return "unknown"
    upper = text.upper()
    if "11KV" in upper:
        return "11_kv"
    if "33KV" in upper:
        return "33_kv"
    return "unknown"


def normalize_state(value: object) -> tuple[str | None, bool]:
    """Normalize state case and the approved OSOGBO-to-OSUN correction."""

    text = clean_text(value)
    if text is None:
        return None, False
    upper = text.upper()
    return ("OSUN", True) if upper == "OSOGBO" else (upper, False)


def normalize_region(value: object) -> tuple[str | None, bool]:
    """Normalize case and remove only a trailing REGION suffix."""

    text = clean_text(value)
    if text is None:
        return None, False
    upper = text.upper()
    normalized = re.sub(r"\s+REGION$", "", upper).strip()
    return normalized, normalized != text


def _raw_text(value: object) -> str | None:
    if value is None:
        return None
    return str(value).strip()


def _valid_coordinate(latitude: Decimal, longitude: Decimal) -> bool:
    return (
        NIGERIA_LATITUDE[0] <= latitude <= NIGERIA_LATITUDE[1]
        and NIGERIA_LONGITUDE[0] <= longitude <= NIGERIA_LONGITUDE[1]
    )


def normalize_coordinates(
    latitude_value: object, longitude_value: object
) -> tuple[Decimal | None, Decimal | None, str | None, list[Issue]]:
    """Validate WGS84 coordinates and return EWKT only for valid points."""

    latitude = clean_decimal(latitude_value)
    longitude = clean_decimal(longitude_value)
    issues: list[Issue] = []
    if latitude is None or longitude is None:
        issues.append(Issue("coordinate_invalid", "error", "latitude/longitude", "Non-numeric"))
        return None, None, None, issues
    if not math.isfinite(float(latitude)) or not math.isfinite(float(longitude)):
        issues.append(Issue("coordinate_invalid", "error", "latitude/longitude", "Non-finite"))
        return None, None, None, issues
    if latitude == 0 and longitude == 0:
        issues.append(Issue("coordinate_zero", "error", "latitude/longitude", "Zero pair"))
        return None, None, None, issues
    if not _valid_coordinate(latitude, longitude):
        if _valid_coordinate(longitude, latitude):
            issues.append(
                Issue("coordinate_swapped", "error", "latitude/longitude", "Plausibly swapped")
            )
        else:
            issues.append(
                Issue(
                    "coordinate_out_of_bounds",
                    "error",
                    "latitude/longitude",
                    "Outside Nigeria bounds",
                )
            )
        return None, None, None, issues
    return latitude, longitude, f"SRID=4326;POINT({longitude} {latitude})", issues


def normalize_record(raw: dict[str, object]) -> tuple[NormalizedAsset, list[Issue]]:
    """Normalize one source row and emit deterministic row-level issues."""

    issues: list[Issue] = []
    asset_id = clean_text(raw.get("Asset ID"))
    asset_type = clean_text(raw.get("Asset Type"))
    dss_name = clean_text(raw.get("DSS_Name"))
    status = normalize_status(raw.get("Status"))
    condition = normalize_condition(raw.get("DSS_Condition"))
    metering = normalize_metering(raw.get("DSS_Fp_with_meter"))
    meter_number = clean_text(raw.get("DSS_MeterNo"))
    voltage_ratio_raw = _raw_text(raw.get("DSS_Voltage_Ratio"))
    voltage_level = normalize_voltage(raw.get("DSS_Voltage_Ratio"))
    state, state_corrected = normalize_state(raw.get("DSS_State"))
    region, region_corrected = normalize_region(raw.get("Region"))
    latitude, longitude, geom, coordinate_issues = normalize_coordinates(
        raw.get("Latitude"), raw.get("Longtitude")
    )
    issues.extend(coordinate_issues)

    for field, value in (("asset_id", asset_id), ("dss_name", dss_name), ("state", state)):
        if value is None:
            issues.append(Issue("missing_mandatory", "error", field, "Required value missing"))
    if status is None:
        issues.append(Issue("status_invalid", "error", "status", "Unrecognized status"))
    if condition == "unknown":
        issues.append(
            Issue("condition_unknown", "warning", "condition", "Not classifiable as good/bad")
        )
    raw_condition = clean_text(raw.get("DSS_Condition"))
    if raw_condition is not None and raw_condition.upper() in SHIFTED_CONDITION_VALUES:
        issues.append(
            Issue("condition_shifted_entry", "error", "condition", "Unrelated shifted value")
        )
    if metering == "unknown":
        issues.append(
            Issue("metering_unknown", "warning", "feeder_pillar_metering", "Unrecognized value")
        )
    if metering == "unmetered" and meter_number is not None:
        issues.append(
            Issue(
                "metering_number_conflict",
                "warning",
                "meter_number",
                "Unmetered classification has meter number",
            )
        )
    if voltage_level == "unknown":
        issues.append(Issue("voltage_unknown", "error", "voltage_level", "Unrecognized high side"))
    type_voltage = voltage_from_asset_type(asset_type)
    if type_voltage != "unknown" and voltage_level != "unknown" and type_voltage != voltage_level:
        issues.append(
            Issue(
                "voltage_asset_type_mismatch",
                "warning",
                "voltage_level",
                "Voltage ratio disagrees with asset type",
            )
        )
    if state_corrected:
        issues.append(Issue("state_corrected", "info", "state", "OSOGBO normalized to OSUN"))
    if region_corrected:
        issues.append(Issue("region_normalized", "info", "region", "Case/suffix normalized"))

    feeder_id = clean_text(raw.get("Feeder_ID"))
    feeder_name = clean_text(raw.get("Feeder_Name"))
    if feeder_name is not None and feeder_id is None:
        issues.append(Issue("feeder_id_missing", "warning", "feeder_id", "Name without ID"))
    if feeder_id is not None and feeder_id.upper().startswith("TMP"):
        issues.append(
            Issue("feeder_temporary_id", "info", "feeder_id", "TMP-prefixed survey identifier")
        )

    return (
        NormalizedAsset(
            asset_id=asset_id,
            asset_type=asset_type,
            dss_name=dss_name,
            dss_address=clean_text(raw.get("DSS_Address")),
            owner_site_label=clean_text(raw.get("DSS_Owner")),
            rating_mva_unconfirmed=clean_decimal(raw.get("DSS_Rating")),
            status=status,
            condition=condition,
            feeder_pillar_metering=metering,
            meter_number=meter_number,
            voltage_level=voltage_level,
            voltage_ratio_raw=voltage_ratio_raw,
            state=state,
            region=region,
            business_hub_id=clean_text(raw.get("Bhub_id")),
            business_hub_name=clean_text(raw.get("Bhub_Name")),
            feeder_id=feeder_id,
            feeder_name=feeder_name,
            feeder_band=clean_text(raw.get("Feeder_Band")),
            raw_latitude=_raw_text(raw.get("Latitude")),
            raw_longitude=_raw_text(raw.get("Longtitude")),
            latitude=latitude,
            longitude=longitude,
            geom=geom,
            is_v1_scope=state in V1_STATES,
        ),
        issues,
    )
