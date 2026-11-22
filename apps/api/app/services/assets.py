"""Read-only asset, filter, metadata, and data-quality queries."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field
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


class AssetPage(BaseModel):
    """Paginated asset register result."""

    rows: list[dict[str, Any]]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=200)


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
        rows=[dict(row) for row in result],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_asset(session: Session, asset_id: str, v1_states: tuple[str, ...]) -> dict[str, Any] | None:
    """Return one scoped asset plus named data-quality issues."""

    asset = (
        session.execute(
            select(
                *ASSET_COLUMNS,
                AssetDss.dss_address,
                AssetDss.owner_site_label,
                AssetDss.feeder_band,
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
        ).where(DataQualityIssue.asset_id == asset_id)
    ).mappings()
    return {**dict(asset), "data_quality_issues": [dict(issue) for issue in issues]}


def data_quality_summary(session: Session, v1_states: tuple[str, ...]) -> dict[str, Any]:
    """Count issues by named rule and severity within V1 scope."""

    rows = session.execute(
        select(DataQualityIssue.rule_id, DataQualityIssue.severity, func.count())
        .join(
            AssetDss,
            (AssetDss.ingest_batch_id == DataQualityIssue.ingest_batch_id)
            & (AssetDss.source_row == DataQualityIssue.source_row),
        )
        .where(AssetDss.state.in_(v1_states))
        .group_by(DataQualityIssue.rule_id, DataQualityIssue.severity)
        .order_by(DataQualityIssue.rule_id)
    ).all()
    return {
        "rules": [
            {"rule_id": rule_id, "severity": severity, "count": count}
            for rule_id, severity, count in rows
        ]
    }


def filter_options(
    session: Session,
    v1_states: tuple[str, ...],
    *,
    state: str | None = None,
    region: str | None = None,
) -> dict[str, list[dict[str, Any]] | list[str]]:
    """Return scoped filter options without assuming State→Region nesting."""

    base: list[Any] = [AssetDss.state.in_(v1_states)]
    if state is not None:
        base.append(AssetDss.state == state)
    region_conditions: list[Any] = [*base]
    if region is not None:
        region_conditions.append(AssetDss.region == region)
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
        .where(*region_conditions)
        .distinct()
        .order_by(AssetDss.feeder_name)
    ).all()
    return {
        "states": list(v1_states),
        "regions": [value for value in regions if value is not None],
        "business_hubs": [
            {"id": hub_id, "name": hub_name} for hub_id, hub_name in hubs if hub_name is not None
        ],
        "feeders": [
            {"id": feeder_id, "name": feeder_name}
            for feeder_id, feeder_name in feeders
            if feeder_name is not None
        ],
    }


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
