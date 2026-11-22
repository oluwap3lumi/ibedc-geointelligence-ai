"""Phase 1 read-only API routes."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.dependencies import get_db_session
from app.services.assets import (
    SORT_FIELDS,
    AssetFilters,
    AssetPage,
    FilterOptions,
    data_quality_summary,
    filter_options,
    get_asset,
    list_assets,
    metadata,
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
    return list_assets(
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


@router.get("/assets/{asset_id}", tags=["assets"])
def read_asset(
    asset_id: str, session: DatabaseSession, settings: ApplicationSettings
) -> dict[str, Any]:
    """Return one V1-scoped asset and its quality flags."""

    result = get_asset(session, asset_id, settings.v1_states)
    if result is None:
        raise HTTPException(status_code=404, detail="Asset not found in V1 scope")
    return result


@router.get("/data-quality/summary", tags=["data-quality"])
def read_data_quality_summary(
    session: DatabaseSession, settings: ApplicationSettings
) -> dict[str, Any]:
    """Return counts for each named validation rule."""

    return data_quality_summary(session, settings.v1_states)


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
