"""Read-only asset, filter, metadata, and data-quality queries."""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session

from app.db.models import AssetDss, DataQualityIssue, IngestBatch


class AssetFilters(BaseModel):
    """Allowlisted asset-register filters."""

    state: str | None = None
    region: str | None = None
    business_hub_id: str | None = None
    feeder_id: str | None = None
    status: str | None = None
    condition: str | None = None
    voltage_level: str | None = None
    feeder_pillar_metering: str | None = None
    search: str | None = None


class AssetSummary(BaseModel):
    """Typed register row returned by bounded list queries."""

    id: int
    asset_id: str | None
    dss_name: str | None
    state: str | None
    region: str | None
    business_hub_id: str | None
    business_hub_name: str | None
    feeder_id: str | None
    feeder_name: str | None
    status: str | None
    condition: str
    feeder_pillar_metering: str
    voltage_level: str
    rating_mva_unconfirmed: Decimal | None
    latitude: Decimal | None
    longitude: Decimal | None


class AssetPage(BaseModel):
    """Paginated asset register result."""

    rows: list[AssetSummary]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=200)


class DataQualityFlag(BaseModel):
    """Named validation flag for one traced source record."""

    rule_id: str
    severity: str
    field_name: str | None
    detail: str


class DataQualityRuleSummary(BaseModel):
    """Aggregate count for one named rule and severity."""

    rule_id: str
    severity: str
    count: int = Field(ge=0)


class DataQualitySummary(BaseModel):
    """Filter-aware named-rule counts."""

    rules: list[DataQualityRuleSummary]


class DataQualityIssueRow(DataQualityFlag):
    """Quality issue joined to minimal normalized register context."""

    id: int
    row_id: int
    asset_id: str | None
    dss_name: str | None
    state: str | None
    region: str | None
    source_row: int | None


class DataQualityIssuePage(BaseModel):
    """Bounded quality-issue drill-down page."""

    rows: list[DataQualityIssueRow]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=200)


class AssetDetail(AssetSummary):
    """One uniquely identified register row with traceability and quality flags."""

    dss_address: str | None
    owner_site_label: str | None
    feeder_band: str | None
    source_row: int
    ingest_batch_id: UUID
    data_quality_issues: list[DataQualityFlag]


class FilterOption(BaseModel):
    """Identifier and recorded display name for an operational filter option."""

    id: str
    name: str


class FilterOptions(BaseModel):
    """Authoritative values for geographic, operational, and classification filters."""

    states: list[str]
    regions: list[str]
    business_hubs: list[FilterOption]
    feeders: list[FilterOption]
    statuses: list[str]
    conditions: list[str]
    voltage_levels: list[str]
    feeder_pillar_metering: list[str]


class MapBounds(BaseModel):
    """Validated WGS84 viewport bounds."""

    xmin: float = Field(ge=2.5, le=15)
    ymin: float = Field(ge=4, le=14)
    xmax: float = Field(ge=2.5, le=15)
    ymax: float = Field(ge=4, le=14)

    @model_validator(mode="after")
    def validate_order(self) -> MapBounds:
        """Require a non-empty west/east and south/north extent."""

        if self.xmin >= self.xmax or self.ymin >= self.ymax:
            raise ValueError("Map bounds must have increasing coordinates")
        return self


class GeoJsonPoint(BaseModel):
    """GeoJSON point geometry in longitude/latitude order."""

    type: Literal["Point"] = "Point"
    coordinates: tuple[float, float]


class MapAssetProperties(BaseModel):
    """Minimal, non-sensitive properties required by map rendering."""

    row_id: int
    asset_id: str | None
    dss_name: str | None
    state: str | None
    region: str | None
    status: str | None
    condition: str
    voltage_level: str
    feeder_pillar_metering: str


class MapAssetFeature(BaseModel):
    """One valid-coordinate DSS map feature."""

    type: Literal["Feature"] = "Feature"
    id: int
    geometry: GeoJsonPoint
    properties: MapAssetProperties


class MapCoverage(BaseModel):
    """Coverage and viewport evidence accompanying map features."""

    total_matches: int = Field(ge=0)
    mappable_matches: int = Field(ge=0)
    excluded_invalid_coordinates: int = Field(ge=0)
    viewport_matches: int = Field(ge=0)
    returned_features: int = Field(ge=0)
    truncated: bool


class MapFeatureCollection(BaseModel):
    """GeoJSON feature collection with coverage as a foreign member."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[MapAssetFeature]
    metadata: MapCoverage


class NearbyAsset(BaseModel):
    """One nearby register row and its geodesic distance from the origin."""

    row_id: int
    dss_name: str | None
    asset_id: str | None
    distance_metres: float


class NearbyAssets(BaseModel):
    """Nearest rows and the full number of spatial matches."""

    total: int
    rows: list[NearbyAsset]


class DistanceMeasurement(BaseModel):
    """Geodesic distance between two WGS84 points."""

    distance_metres: float


def geography_point(longitude: float, latitude: float) -> Any:
    """Build a WGS84 geography point from decimal degrees."""

    return func.geography(func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326))


def measure_distance(
    session: Session, start: tuple[float, float], end: tuple[float, float]
) -> DistanceMeasurement:
    """Measure straight-line geodesic distance in metres."""

    distance = session.execute(
        select(func.ST_Distance(geography_point(*start), geography_point(*end)))
    ).scalar_one()
    return DistanceMeasurement(distance_metres=distance)


def nearby_assets(
    session: Session,
    filters: AssetFilters,
    v1_states: tuple[str, ...],
    origin: tuple[float, float],
    radius_metres: float,
) -> NearbyAssets:
    """Return up to 50 nearest valid DSS records in the requested radius."""

    point = geography_point(*origin)
    location = func.geography(AssetDss.geom)
    distance = func.ST_Distance(location, point).label("distance_metres")
    rows = (
        session.execute(
            select(
                AssetDss.id.label("row_id"),
                AssetDss.dss_name,
                AssetDss.asset_id,
                distance,
                func.count().over().label("total"),
            )
            .where(
                *_conditions(filters, v1_states),
                AssetDss.geom.is_not(None),
                func.ST_DWithin(location, point, radius_metres),
            )
            .order_by(distance, AssetDss.id)
            .limit(50)
        )
        .mappings()
        .all()
    )
    return NearbyAssets(
        total=rows[0]["total"] if rows else 0,
        rows=[NearbyAsset.model_validate(dict(row)) for row in rows],
    )


ASSET_COLUMNS = (
    AssetDss.id,
    AssetDss.asset_id,
    AssetDss.dss_name,
    AssetDss.state,
    AssetDss.region,
    AssetDss.business_hub_id,
    AssetDss.business_hub_name,
    AssetDss.feeder_id,
    AssetDss.feeder_name,
    AssetDss.status,
    AssetDss.condition,
    AssetDss.feeder_pillar_metering,
    AssetDss.voltage_level,
    AssetDss.rating_mva_unconfirmed,
    AssetDss.latitude,
    AssetDss.longitude,
)

SORT_FIELDS = {
    "asset_id": AssetDss.asset_id,
    "dss_name": AssetDss.dss_name,
    "state": AssetDss.state,
    "region": AssetDss.region,
    "status": AssetDss.status,
    "condition": AssetDss.condition,
    "rating": AssetDss.rating_mva_unconfirmed,
}


def _conditions(filters: AssetFilters, v1_states: tuple[str, ...]) -> list[Any]:
    conditions: list[Any] = [AssetDss.state.in_(v1_states)]
    for column, value in (
        (AssetDss.state, filters.state),
        (AssetDss.region, filters.region),
        (AssetDss.business_hub_id, filters.business_hub_id),
        (AssetDss.feeder_id, filters.feeder_id),
        (AssetDss.status, filters.status),
        (AssetDss.condition, filters.condition),
        (AssetDss.voltage_level, filters.voltage_level),
        (AssetDss.feeder_pillar_metering, filters.feeder_pillar_metering),
    ):
        if value is not None:
            conditions.append(column == value)
    if filters.search:
        term = f"%{filters.search.strip()}%"
        conditions.append(AssetDss.asset_id.ilike(term) | AssetDss.dss_name.ilike(term))
    return conditions


def list_assets(
    session: Session,
    filters: AssetFilters,
    *,
    v1_states: tuple[str, ...],
    page: int,
    page_size: int,
    sort_by: str,
    sort_direction: Literal["asc", "desc"],
) -> AssetPage:
    """Return a bounded, allowlisted asset page."""

    conditions = _conditions(filters, v1_states)
    total = session.scalar(select(func.count()).select_from(AssetDss).where(*conditions)) or 0
    sort_column = SORT_FIELDS[sort_by]
    ordering = desc(sort_column) if sort_direction == "desc" else asc(sort_column)
    result = session.execute(
        select(*ASSET_COLUMNS)
        .where(*conditions)
        .order_by(ordering.nulls_last(), AssetDss.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).mappings()
    return AssetPage(
        rows=[AssetSummary.model_validate(dict(row)) for row in result],
        total=total,
        page=page,
        page_size=page_size,
    )


def map_assets(
    session: Session,
    filters: AssetFilters,
    bounds: MapBounds,
    *,
    v1_states: tuple[str, ...],
    limit: int,
) -> MapFeatureCollection:
    """Return valid real DSS points inside a WGS84 viewport with coverage evidence."""

    conditions = _conditions(filters, v1_states)
    total_matches = (
        session.scalar(select(func.count()).select_from(AssetDss).where(*conditions)) or 0
    )
    mappable_conditions = [*conditions, AssetDss.geom.is_not(None)]
    mappable_matches = (
        session.scalar(select(func.count()).select_from(AssetDss).where(*mappable_conditions)) or 0
    )
    viewport = func.ST_MakeEnvelope(bounds.xmin, bounds.ymin, bounds.xmax, bounds.ymax, 4326)
    viewport_conditions = [*mappable_conditions, func.ST_Intersects(AssetDss.geom, viewport)]
    viewport_matches = (
        session.scalar(select(func.count()).select_from(AssetDss).where(*viewport_conditions)) or 0
    )
    rows = session.execute(
        select(
            AssetDss.id,
            AssetDss.asset_id,
            AssetDss.dss_name,
            AssetDss.state,
            AssetDss.region,
            AssetDss.status,
            AssetDss.condition,
            AssetDss.voltage_level,
            AssetDss.feeder_pillar_metering,
            func.ST_Y(AssetDss.geom).label("latitude"),
            func.ST_X(AssetDss.geom).label("longitude"),
        )
        .where(*viewport_conditions)
        .order_by(AssetDss.id)
        .limit(limit)
    ).mappings()
    features = [
        MapAssetFeature(
            id=row.id,
            geometry=GeoJsonPoint(coordinates=(float(row.longitude), float(row.latitude))),
            properties=MapAssetProperties(
                row_id=row.id,
                asset_id=row.asset_id,
                dss_name=row.dss_name,
                state=row.state,
                region=row.region,
                status=row.status,
                condition=row.condition,
                voltage_level=row.voltage_level,
                feeder_pillar_metering=row.feeder_pillar_metering,
            ),
        )
        for row in rows
    ]
    return MapFeatureCollection(
        features=features,
        metadata=MapCoverage(
            total_matches=total_matches,
            mappable_matches=mappable_matches,
            excluded_invalid_coordinates=total_matches - mappable_matches,
            viewport_matches=viewport_matches,
            returned_features=len(features),
            truncated=viewport_matches > len(features),
        ),
    )


def get_asset(session: Session, asset_id: str, v1_states: tuple[str, ...]) -> AssetDetail | None:
    """Return one scoped asset plus named data-quality issues."""

    asset = (
        session.execute(
            select(
                *ASSET_COLUMNS,
                AssetDss.dss_address,
                AssetDss.owner_site_label,
                AssetDss.feeder_band,
                AssetDss.source_row,
                AssetDss.ingest_batch_id,
            )
            .where(AssetDss.asset_id == asset_id, AssetDss.state.in_(v1_states))
            .order_by(AssetDss.source_row)
            .limit(1)
        )
        .mappings()
        .one_or_none()
    )
    if asset is None:
        return None
    issues = session.execute(
        select(
            DataQualityIssue.rule_id,
            DataQualityIssue.severity,
            DataQualityIssue.field_name,
            DataQualityIssue.detail,
        ).where(
            DataQualityIssue.ingest_batch_id == asset["ingest_batch_id"],
            DataQualityIssue.source_row == asset["source_row"],
        )
    ).mappings()
    return AssetDetail.model_validate(
        {**dict(asset), "data_quality_issues": [dict(issue) for issue in issues]}
    )


def get_asset_row(session: Session, row_id: int, v1_states: tuple[str, ...]) -> AssetDetail | None:
    """Return one exact cleaned row without collapsing duplicate asset IDs."""

    asset = (
        session.execute(
            select(
                *ASSET_COLUMNS,
                AssetDss.dss_address,
                AssetDss.owner_site_label,
                AssetDss.feeder_band,
                AssetDss.source_row,
                AssetDss.ingest_batch_id,
            ).where(AssetDss.id == row_id, AssetDss.state.in_(v1_states))
        )
        .mappings()
        .one_or_none()
    )
    if asset is None:
        return None
    issues = session.execute(
        select(
            DataQualityIssue.rule_id,
            DataQualityIssue.severity,
            DataQualityIssue.field_name,
            DataQualityIssue.detail,
        ).where(
            DataQualityIssue.ingest_batch_id == asset["ingest_batch_id"],
            DataQualityIssue.source_row == asset["source_row"],
        )
    ).mappings()
    return AssetDetail.model_validate(
        {**dict(asset), "data_quality_issues": [dict(issue) for issue in issues]}
    )


def iter_assets_for_export(
    session: Session,
    filters: AssetFilters,
    v1_states: tuple[str, ...],
) -> Iterator[dict[str, Any]]:
    """Stream filtered register rows in stable asset-ID order."""

    result = session.execute(
        select(*ASSET_COLUMNS)
        .where(*_conditions(filters, v1_states))
        .order_by(AssetDss.asset_id.asc().nulls_last(), AssetDss.id)
    ).mappings()
    yield from (dict(row) for row in result)


def data_quality_summary(
    session: Session, v1_states: tuple[str, ...], filters: AssetFilters | None = None
) -> DataQualitySummary:
    """Count issues by named rule and severity within V1 scope."""

    rows = session.execute(
        select(DataQualityIssue.rule_id, DataQualityIssue.severity, func.count())
        .join(
            AssetDss,
            (AssetDss.ingest_batch_id == DataQualityIssue.ingest_batch_id)
            & (AssetDss.source_row == DataQualityIssue.source_row),
        )
        .where(*_conditions(filters or AssetFilters(), v1_states))
        .group_by(DataQualityIssue.rule_id, DataQualityIssue.severity)
        .order_by(DataQualityIssue.rule_id)
    ).all()
    return DataQualitySummary(
        rules=[
            DataQualityRuleSummary(rule_id=rule_id, severity=severity, count=count)
            for rule_id, severity, count in rows
        ]
    )


def list_data_quality_issues(
    session: Session,
    filters: AssetFilters,
    *,
    v1_states: tuple[str, ...],
    page: int,
    page_size: int,
    rule_id: str | None = None,
    severity: str | None = None,
) -> DataQualityIssuePage:
    """Return a bounded issue page joined to exact cleaned rows."""

    conditions = _conditions(filters, v1_states)
    if rule_id:
        conditions.append(DataQualityIssue.rule_id == rule_id)
    if severity:
        conditions.append(DataQualityIssue.severity == severity)
    join_on = (AssetDss.ingest_batch_id == DataQualityIssue.ingest_batch_id) & (
        AssetDss.source_row == DataQualityIssue.source_row
    )
    total = (
        session.scalar(
            select(func.count())
            .select_from(DataQualityIssue)
            .join(AssetDss, join_on)
            .where(*conditions)
        )
        or 0
    )
    rows = session.execute(
        select(
            DataQualityIssue.id,
            AssetDss.id.label("row_id"),
            AssetDss.asset_id,
            AssetDss.dss_name,
            AssetDss.state,
            AssetDss.region,
            DataQualityIssue.source_row,
            DataQualityIssue.rule_id,
            DataQualityIssue.severity,
            DataQualityIssue.field_name,
            DataQualityIssue.detail,
        )
        .join(AssetDss, join_on)
        .where(*conditions)
        .order_by(DataQualityIssue.severity, DataQualityIssue.rule_id, DataQualityIssue.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).mappings()
    return DataQualityIssuePage(
        rows=[DataQualityIssueRow.model_validate(dict(row)) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def filter_options(
    session: Session,
    v1_states: tuple[str, ...],
    *,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
) -> FilterOptions:
    """Return scoped filter options without assuming State→Region nesting."""

    base: list[Any] = [AssetDss.state.in_(v1_states)]
    if state is not None:
        base.append(AssetDss.state == state)
    region_conditions: list[Any] = [*base]
    if region is not None:
        region_conditions.append(AssetDss.region == region)
    feeder_conditions = [*region_conditions]
    if business_hub_id is not None:
        feeder_conditions.append(AssetDss.business_hub_id == business_hub_id)
    regions = session.scalars(
        select(AssetDss.region).where(*base).distinct().order_by(AssetDss.region)
    ).all()
    hubs = session.execute(
        select(AssetDss.business_hub_id, AssetDss.business_hub_name)
        .where(*region_conditions)
        .distinct()
        .order_by(AssetDss.business_hub_name)
    ).all()
    feeders = session.execute(
        select(AssetDss.feeder_id, AssetDss.feeder_name)
        .where(*feeder_conditions)
        .distinct()
        .order_by(AssetDss.feeder_name)
    ).all()

    def distinct_values(column: Any) -> list[str]:
        return [
            value
            for value in session.scalars(
                select(column).where(*base).distinct().order_by(column)
            ).all()
            if value is not None
        ]

    return FilterOptions(
        states=list(v1_states),
        regions=[value for value in regions if value is not None],
        business_hubs=[
            FilterOption(id=hub_id, name=hub_name)
            for hub_id, hub_name in hubs
            if hub_id is not None and hub_name is not None
        ],
        feeders=[
            FilterOption(id=feeder_id, name=feeder_name)
            for feeder_id, feeder_name in feeders
            if feeder_id is not None and feeder_name is not None
        ],
        statuses=distinct_values(AssetDss.status),
        conditions=distinct_values(AssetDss.condition),
        voltage_levels=distinct_values(AssetDss.voltage_level),
        feeder_pillar_metering=distinct_values(AssetDss.feeder_pillar_metering),
    )


def metadata(session: Session, v1_states: tuple[str, ...], snapshot_date: str) -> dict[str, Any]:
    """Return aggregate snapshot and scope metadata."""

    batch = session.scalar(
        select(IngestBatch)
        .where(IngestBatch.status == "completed")
        .order_by(IngestBatch.started_at.desc())
    )
    if batch is None:
        return {"snapshot_date": snapshot_date, "v1_states": list(v1_states), "ingested": False}
    v1_count = (
        session.scalar(
            select(func.count()).select_from(AssetDss).where(AssetDss.state.in_(v1_states))
        )
        or 0
    )
    return {
        "snapshot_date": snapshot_date,
        "v1_states": list(v1_states),
        "ingested": True,
        "batch_id": str(batch.id),
        "staged_count": batch.staged_count,
        "cleaned_count": batch.cleaned_count,
        "invalid_count": batch.invalid_count,
        "v1_scope_count": v1_count,
    }
