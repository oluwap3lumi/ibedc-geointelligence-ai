"""Documented Phase 1 KPI calculations with explicit coverage."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.models import AssetDss


class KpiFilters(BaseModel):
    """Allowlisted filters shared by Phase 1 analytical services."""

    model_config = ConfigDict(frozen=True)

    states: tuple[str, ...] = ("OYO", "OGUN", "KWARA")
    region: str | None = None
    business_hub_id: str | None = None
    feeder_id: str | None = None
    status: str | None = None
    condition: str | None = None
    voltage_level: str | None = None
    feeder_pillar_metering: str | None = None


class Coverage(BaseModel):
    """Inspectable metric coverage, never an extrapolation."""

    used: int = Field(ge=0)
    eligible: int = Field(ge=0)
    percent: float = Field(ge=0, le=100)
    note: str


class DistributionMetric(BaseModel):
    """Categorical counts plus classification coverage."""

    counts: dict[str, int]
    coverage: Coverage


class RatingMetric(BaseModel):
    """Provisional source-rating sum with unconfirmed units."""

    total: Decimal
    unit: str = "probable MVA - unit unconfirmed"
    coverage: Coverage


class KpiSnapshot(BaseModel):
    """Phase 1 KPI payload used by API and later reports."""

    total_dss_records: int
    status: DistributionMetric
    condition: DistributionMetric
    feeder_pillar_metering: DistributionMetric
    voltage_level: DistributionMetric
    recorded_transformer_rating: RatingMetric
    filters: KpiFilters


class ComparisonRow(BaseModel):
    """Documented record counts for one comparison dimension value."""

    key: str
    label: str
    total: int = Field(ge=0)
    active: int = Field(ge=0)
    inactive: int = Field(ge=0)
    unknown_status: int = Field(ge=0)
    metered: int = Field(ge=0)
    unmetered: int = Field(ge=0)
    unknown_metering: int = Field(ge=0)


class RatingDistributionRow(BaseModel):
    """Count at one exact, unconverted recorded rating value."""

    rating: Decimal
    count: int = Field(ge=0)


class DashboardBreakdowns(BaseModel):
    """Supporting dashboard groupings calculated from the same filtered record scope."""

    states: list[ComparisonRow]
    regions: list[ComparisonRow]
    feeders: list[ComparisonRow]
    exact_ratings: list[RatingDistributionRow]
    rating_coverage: Coverage
    filters: KpiFilters


def _coverage(used: int, eligible: int, noun: str) -> Coverage:
    percent = round((used / eligible * 100) if eligible else 0.0, 2)
    return Coverage(
        used=used,
        eligible=eligible,
        percent=percent,
        note=f"{used:,} of {eligible:,} scoped records have {noun}",
    )


def _filtered_query(filters: KpiFilters) -> Select[Any]:
    query = select(
        AssetDss.state,
        AssetDss.region,
        AssetDss.business_hub_id,
        AssetDss.feeder_id,
        AssetDss.status,
        AssetDss.condition,
        AssetDss.voltage_level,
        AssetDss.feeder_pillar_metering,
        AssetDss.rating_mva_unconfirmed,
    )
    if filters.states:
        query = query.where(AssetDss.state.in_(filters.states))
    for column, value in (
        (AssetDss.region, filters.region),
        (AssetDss.business_hub_id, filters.business_hub_id),
        (AssetDss.feeder_id, filters.feeder_id),
        (AssetDss.status, filters.status),
        (AssetDss.condition, filters.condition),
        (AssetDss.voltage_level, filters.voltage_level),
        (AssetDss.feeder_pillar_metering, filters.feeder_pillar_metering),
    ):
        if value is not None:
            query = query.where(column == value)
    return query


def _distribution(
    session: Session,
    query: Select[Any],
    field_name: str,
    classified_values: frozenset[str],
) -> DistributionMetric:
    subquery = query.subquery()
    field = subquery.c[field_name]
    rows = session.execute(select(field, func.count()).group_by(field)).all()
    counts = {str(value) if value is not None else "unknown": count for value, count in rows}
    return distribution_from_counts(counts, field_name, classified_values)


CONDITION_VALUES = frozenset({"good", "bad"})
METERING_VALUES = frozenset({"metered", "unmetered"})


def distribution_from_counts(
    counts: dict[str, int], field_name: str, classified_values: frozenset[str]
) -> DistributionMetric:
    """Apply the shared dashboard coverage rule to a grouped count."""

    eligible = sum(counts.values())
    used = sum(count for value, count in counts.items() if value in classified_values)
    return DistributionMetric(
        counts=counts,
        coverage=_coverage(used, eligible, f"classified {field_name.replace('_', ' ')}"),
    )


def get_kpis(session: Session, filters: KpiFilters | None = None) -> KpiSnapshot:
    """Calculate all documented Phase 1 KPIs from one allowlisted scope."""

    resolved = filters or KpiFilters()
    query = _filtered_query(resolved)
    subquery = query.subquery()
    total = session.scalar(select(func.count()).select_from(subquery)) or 0
    rating_total, rating_used = session.execute(
        select(
            func.coalesce(func.sum(subquery.c.rating_mva_unconfirmed), 0),
            func.count(subquery.c.rating_mva_unconfirmed),
        )
    ).one()
    return KpiSnapshot(
        total_dss_records=total,
        status=_distribution(session, query, "status", frozenset({"active", "inactive"})),
        condition=_distribution(session, query, "condition", CONDITION_VALUES),
        feeder_pillar_metering=_distribution(
            session,
            query,
            "feeder_pillar_metering",
            METERING_VALUES,
        ),
        voltage_level=_distribution(session, query, "voltage_level", frozenset({"11_kv", "33_kv"})),
        recorded_transformer_rating=RatingMetric(
            total=Decimal(rating_total),
            coverage=_coverage(rating_used, total, "valid recorded rating data"),
        ),
        filters=resolved,
    )


def _comparison_rows(
    session: Session,
    query: Select[Any],
    key_name: str,
    *,
    label_name: str | None = None,
    limit: int | None = None,
) -> list[ComparisonRow]:
    """Group the filtered scope without changing KPI denominators."""

    subquery = query.subquery()
    key = subquery.c[key_name]
    label = subquery.c[label_name] if label_name else key
    total = func.count()
    active_count = func.count().filter(subquery.c.status == "active")
    inactive_count = func.count().filter(subquery.c.status == "inactive")
    metered_count = func.count().filter(subquery.c.feeder_pillar_metering == "metered")
    unmetered_count = func.count().filter(subquery.c.feeder_pillar_metering == "unmetered")
    statement = (
        select(
            key,
            func.min(label),
            total,
            active_count,
            inactive_count,
            total - active_count - inactive_count,
            metered_count,
            unmetered_count,
            total - metered_count - unmetered_count,
        )
        .where(key.is_not(None))
        .group_by(key)
        .order_by(total.desc(), key)
    )
    if limit is not None:
        statement = statement.limit(limit)
    return [
        ComparisonRow(
            key=str(value),
            label=str(recorded_label or value),
            total=count,
            active=active,
            inactive=inactive,
            unknown_status=unknown,
            metered=metered,
            unmetered=unmetered,
            unknown_metering=unknown_metering,
        )
        for (
            value,
            recorded_label,
            count,
            active,
            inactive,
            unknown,
            metered,
            unmetered,
            unknown_metering,
        ) in session.execute(statement)
    ]


def get_dashboard_breakdowns(
    session: Session, filters: KpiFilters | None = None
) -> DashboardBreakdowns:
    """Return supporting comparison counts for the Executive Command Centre."""

    resolved = filters or KpiFilters()
    query = _filtered_query(resolved).add_columns(
        AssetDss.feeder_name,
    )
    subquery = query.subquery()
    total = session.scalar(select(func.count()).select_from(subquery)) or 0
    rating_rows = session.execute(
        select(subquery.c.rating_mva_unconfirmed, func.count())
        .where(subquery.c.rating_mva_unconfirmed > 0)
        .group_by(subquery.c.rating_mva_unconfirmed)
        .order_by(func.count().desc(), subquery.c.rating_mva_unconfirmed.desc())
        .limit(10)
    )
    rating_used = (
        session.scalar(select(func.count(subquery.c.rating_mva_unconfirmed)).select_from(subquery))
        or 0
    )
    return DashboardBreakdowns(
        states=_comparison_rows(session, query, "state"),
        regions=_comparison_rows(session, query, "region"),
        feeders=_comparison_rows(session, query, "feeder_id", label_name="feeder_name", limit=10),
        exact_ratings=[
            RatingDistributionRow(rating=Decimal(rating), count=count)
            for rating, count in rating_rows
        ],
        rating_coverage=_coverage(rating_used, total, "valid recorded rating data"),
        filters=resolved,
    )
