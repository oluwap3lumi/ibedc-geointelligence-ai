"""Phase 1 read-only API routes."""

import csv
import io
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import Field
from sqlalchemy.orm import Session

from app.core.auth import EXPORT_ROLES, Authenticated, require_analyst
from app.core.config import Settings, get_settings
from app.db.dependencies import get_db_session
from app.services.assets import (
    SORT_FIELDS,
    AssetDetail,
    AssetFilters,
    AssetPage,
    DataQualityIssuePage,
    DataQualitySummary,
    DistanceMeasurement,
    FilterOptions,
    MapBounds,
    MapFeatureCollection,
    NearbyAssets,
    data_quality_summary,
    filter_options,
    get_asset,
    get_asset_row,
    iter_assets_for_export,
    list_assets,
    list_data_quality_issues,
    map_assets,
    measure_distance,
    metadata,
    nearby_assets,
)
from app.services.kpis import (
    DashboardBreakdowns,
    KpiFilters,
    KpiSnapshot,
    get_dashboard_breakdowns,
    get_kpis,
)

router = APIRouter(prefix="/api/v1")
DatabaseSession = Annotated[Session, Depends(get_db_session)]
ApplicationSettings = Annotated[Settings, Depends(get_settings)]


@router.get("/map/demo-network.geojson", tags=["map"], response_class=FileResponse)
def read_demo_network() -> FileResponse:
    """Serve the isolated, reproducible demonstration overlay."""

    path = Path(__file__).resolve().parents[2] / "services" / "demo_network.geojson"
    return FileResponse(path, media_type="application/geo+json")


@router.get("/meta", tags=["metadata"])
def read_meta(session: DatabaseSession, settings: ApplicationSettings) -> dict[str, Any]:
    """Return data snapshot, scope, and reconciliation metadata."""

    return metadata(session, settings.v1_states, settings.data_snapshot_date)


@router.get("/kpis", response_model=KpiSnapshot, tags=["analytics"])
def read_kpis(
    session: DatabaseSession,
    settings: ApplicationSettings,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
) -> KpiSnapshot:
    """Return documented KPIs with explicit coverage."""

    states = (state.upper(),) if state else settings.v1_states
    if any(value not in settings.v1_states for value in states):
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    return get_kpis(
        session,
        KpiFilters(
            states=states,
            region=region,
            business_hub_id=business_hub_id,
            feeder_id=feeder_id,
            status=status,
            condition=condition,
            voltage_level=voltage_level,
            feeder_pillar_metering=feeder_pillar_metering,
        ),
    )


@router.get("/dashboard/breakdowns", response_model=DashboardBreakdowns, tags=["analytics"])
def read_dashboard_breakdowns(
    session: DatabaseSession,
    settings: ApplicationSettings,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
) -> DashboardBreakdowns:
    """Return documented supporting breakdowns for the dashboard."""

    states = (state.upper(),) if state else settings.v1_states
    if any(value not in settings.v1_states for value in states):
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    return get_dashboard_breakdowns(
        session,
        KpiFilters(
            states=states,
            region=region,
            business_hub_id=business_hub_id,
            feeder_id=feeder_id,
            status=status,
            condition=condition,
            voltage_level=voltage_level,
            feeder_pillar_metering=feeder_pillar_metering,
        ),
    )


@router.get("/assets", response_model=AssetPage, tags=["assets"])
def read_assets(
    request: Request,
    session: DatabaseSession,
    settings: ApplicationSettings,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    sort_by: Literal[
        "asset_id", "dss_name", "state", "region", "status", "condition", "rating"
    ] = "asset_id",
    sort_direction: Literal["asc", "desc"] = "asc",
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
    search: Annotated[str | None, Query(max_length=128)] = None,
) -> AssetPage:
    """Return a V1-scoped, bounded asset page."""

    if sort_by not in SORT_FIELDS:
        raise HTTPException(status_code=422, detail="Unsupported sort field")
    normalized_state = state.upper() if state else None
    if normalized_state is not None and normalized_state not in settings.v1_states:
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    result = list_assets(
        session,
        AssetFilters(
            state=normalized_state,
            region=region,
            business_hub_id=business_hub_id,
            feeder_id=feeder_id,
            status=status,
            condition=condition,
            voltage_level=voltage_level,
            feeder_pillar_metering=feeder_pillar_metering,
            search=search,
        ),
        v1_states=settings.v1_states,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_direction=sort_direction,
    )
    request.state.audit_row_count = len(result.rows)
    return result


@router.get("/map/assets.geojson", response_model=MapFeatureCollection, tags=["map"])
def read_map_assets(
    request: Request,
    session: DatabaseSession,
    settings: ApplicationSettings,
    xmin: Annotated[float, Query(ge=2.5, le=15)],
    ymin: Annotated[float, Query(ge=4, le=14)],
    xmax: Annotated[float, Query(ge=2.5, le=15)],
    ymax: Annotated[float, Query(ge=4, le=14)],
    limit: Annotated[int, Query(ge=1, le=25_000)] = 25_000,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
) -> MapFeatureCollection:
    """Return valid real DSS points for the requested WGS84 viewport."""

    normalized_state = state.upper() if state else None
    if normalized_state is not None and normalized_state not in settings.v1_states:
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    try:
        bounds = MapBounds(xmin=xmin, ymin=ymin, xmax=xmax, ymax=ymax)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    result = map_assets(
        session,
        AssetFilters(
            state=normalized_state,
            region=region,
            business_hub_id=business_hub_id,
            feeder_id=feeder_id,
            status=status,
            condition=condition,
            voltage_level=voltage_level,
            feeder_pillar_metering=feeder_pillar_metering,
        ),
        bounds,
        v1_states=settings.v1_states,
        limit=limit,
    )
    request.state.audit_row_count = len(result.features)
    return result


Longitude = Annotated[float, Query(ge=2.5, le=15)]
Latitude = Annotated[float, Query(ge=4, le=14)]


class NearbyQuery(AssetFilters):
    """Validated map origin, radius and register filters."""

    longitude: float = Field(ge=2.5, le=15)
    latitude: float = Field(ge=4, le=14)
    radius_metres: float = Field(gt=0, le=100_000)


@router.get("/map/distance", response_model=DistanceMeasurement, tags=["map"])
def read_map_distance(
    session: DatabaseSession,
    longitude: Longitude,
    latitude: Latitude,
    end_longitude: Longitude,
    end_latitude: Latitude,
) -> DistanceMeasurement:
    """Measure the geodesic distance between two map clicks."""

    return measure_distance(session, (longitude, latitude), (end_longitude, end_latitude))


@router.get("/map/nearby", response_model=NearbyAssets, tags=["map"])
def read_map_nearby(
    session: DatabaseSession,
    settings: ApplicationSettings,
    query: Annotated[NearbyQuery, Query()],
) -> NearbyAssets:
    """Find the nearest DSS records inside a bounded radius."""

    if query.state:
        query = query.model_copy(update={"state": query.state.upper()})
        if query.state not in settings.v1_states:
            raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    return nearby_assets(
        session, query, settings.v1_states, (query.longitude, query.latitude), query.radius_metres
    )


CSV_FIELDS = (
    "asset_id",
    "dss_name",
    "state",
    "region",
    "business_hub_id",
    "business_hub_name",
    "feeder_id",
    "feeder_name",
    "status",
    "condition",
    "feeder_pillar_metering",
    "voltage_level",
    "rating_mva_unconfirmed",
    "latitude",
    "longitude",
)


def _safe_csv_value(value: Any) -> Any:
    """Neutralize spreadsheet formulas while retaining recorded text."""

    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


@router.get("/assets/export.csv", tags=["assets"], dependencies=[Depends(require_analyst)])
def export_assets_csv(
    session: DatabaseSession,
    settings: ApplicationSettings,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
    search: Annotated[str | None, Query(max_length=128)] = None,
) -> StreamingResponse:
    """Stream a filtered register CSV without writing source data to disk."""

    normalized_state = state.upper() if state else None
    if normalized_state is not None and normalized_state not in settings.v1_states:
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    filters = AssetFilters(
        state=normalized_state,
        region=region,
        business_hub_id=business_hub_id,
        feeder_id=feeder_id,
        status=status,
        condition=condition,
        voltage_level=voltage_level,
        feeder_pillar_metering=feeder_pillar_metering,
        search=search,
    )

    def generate() -> Iterator[str]:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in iter_assets_for_export(session, filters, settings.v1_states):
            writer.writerow({key: _safe_csv_value(row.get(key)) for key in CSV_FIELDS})
            if buffer.tell() >= 256 * 1024:
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate(0)
        if buffer.tell():
            yield buffer.getvalue()

    return StreamingResponse(
        generate(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=ibedc-assets-filtered.csv"},
    )


@router.get("/assets/rows/{row_id}", response_model=AssetDetail, tags=["assets"])
def read_asset_row(
    row_id: int, session: DatabaseSession, settings: ApplicationSettings, identity: Authenticated
) -> AssetDetail:
    """Return one exact V1-scoped register row and its quality flags."""

    result = get_asset_row(session, row_id, settings.v1_states)
    if result is None:
        raise HTTPException(status_code=404, detail="Asset row not found in V1 scope")
    if identity.role not in EXPORT_ROLES:
        return result.model_copy(update={"data_quality_issues": []})
    return result


@router.get("/assets/{asset_id}", response_model=AssetDetail, tags=["assets"])
def read_asset(
    asset_id: str, session: DatabaseSession, settings: ApplicationSettings, identity: Authenticated
) -> AssetDetail:
    """Return one V1-scoped asset and its quality flags."""

    result = get_asset(session, asset_id, settings.v1_states)
    if result is None:
        raise HTTPException(status_code=404, detail="Asset not found in V1 scope")
    if identity.role not in EXPORT_ROLES:
        return result.model_copy(update={"data_quality_issues": []})
    return result


@router.get("/data-quality/summary", response_model=DataQualitySummary, tags=["data-quality"])
def read_data_quality_summary(
    session: DatabaseSession,
    settings: ApplicationSettings,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
) -> DataQualitySummary:
    """Return counts for each named validation rule."""

    normalized_state = state.upper() if state else None
    if normalized_state is not None and normalized_state not in settings.v1_states:
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    return data_quality_summary(
        session,
        settings.v1_states,
        AssetFilters(
            state=normalized_state,
            region=region,
            business_hub_id=business_hub_id,
            feeder_id=feeder_id,
            status=status,
            condition=condition,
            voltage_level=voltage_level,
            feeder_pillar_metering=feeder_pillar_metering,
        ),
    )


@router.get(
    "/data-quality/issues",
    response_model=DataQualityIssuePage,
    tags=["data-quality"],
    dependencies=[Depends(require_analyst)],
)
def read_data_quality_issues(
    request: Request,
    session: DatabaseSession,
    settings: ApplicationSettings,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    rule_id: str | None = None,
    severity: Literal["info", "warning", "error"] | None = None,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
    feeder_id: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    voltage_level: str | None = None,
    feeder_pillar_metering: str | None = None,
) -> DataQualityIssuePage:
    """Return validation issues linked to exact register rows."""

    normalized_state = state.upper() if state else None
    if normalized_state is not None and normalized_state not in settings.v1_states:
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    result = list_data_quality_issues(
        session,
        AssetFilters(
            state=normalized_state,
            region=region,
            business_hub_id=business_hub_id,
            feeder_id=feeder_id,
            status=status,
            condition=condition,
            voltage_level=voltage_level,
            feeder_pillar_metering=feeder_pillar_metering,
        ),
        v1_states=settings.v1_states,
        page=page,
        page_size=page_size,
        rule_id=rule_id,
        severity=severity,
    )
    request.state.audit_row_count = len(result.rows)
    return result


@router.get("/filters/options", response_model=FilterOptions, tags=["metadata"])
def read_filter_options(
    session: DatabaseSession,
    settings: ApplicationSettings,
    state: str | None = None,
    region: str | None = None,
    business_hub_id: str | None = None,
) -> FilterOptions:
    """Return operational filter options without State→Region nesting assumptions."""

    normalized_state = state.upper() if state else None
    if normalized_state is not None and normalized_state not in settings.v1_states:
        raise HTTPException(status_code=422, detail="State is outside the configured V1 scope")
    return filter_options(
        session,
        settings.v1_states,
        state=normalized_state,
        region=region,
        business_hub_id=business_hub_id,
    )
