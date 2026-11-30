"""Allowlisted DSS queries for future governed Copilot tools."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import ColumnElement, Engine, Select, func, select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import AssetDss, DataQualityIssue
from app.db.session import create_database_engine
from app.services.assets import geography_point

FieldName = Literal[
    "state",
    "region",
    "business_hub_id",
    "feeder_id",
    "status",
    "condition",
    "voltage_level",
    "feeder_pillar_metering",
]
FilterValue = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
DIMENSIONS = {
    "state": AssetDss.state,
    "region": AssetDss.region,
    "business_hub_id": AssetDss.business_hub_id,
    "feeder_id": AssetDss.feeder_id,
    "status": AssetDss.status,
    "condition": AssetDss.condition,
    "voltage_level": AssetDss.voltage_level,
    "feeder_pillar_metering": AssetDss.feeder_pillar_metering,
}


class ScopeError(ValueError):
    """The requested state is outside the configured V1 scope."""


class Predicate(BaseModel):
    """A scalar equality or bounded membership predicate against a canonical field."""

    model_config = ConfigDict(extra="forbid")
    field: FieldName
    operator: Literal["eq", "in"]
    values: list[FilterValue] = Field(min_length=1, max_length=20)


class QuerySpec(BaseModel):
    """Bounded read-only register request."""

    model_config = ConfigDict(extra="forbid")
    filters: list[Predicate] = Field(default_factory=list, max_length=8)
    group_by: FieldName | None = None
    aggregate: Literal["count", "sum_recorded_rating"] | None = None
    limit: int = Field(default=50, ge=1, le=50)


class MapFilterSpec(BaseModel):
    """Allowlisted filters for a bounded map highlight action."""

    model_config = ConfigDict(extra="forbid", strict=True)
    filters: list[Predicate] = Field(default_factory=list, max_length=8)
    limit: int = Field(default=50, ge=1, le=50)


class MapMatches(BaseModel):
    """Database evidence and bounded row IDs for a map filter."""

    total: int
    mappable: int
    row_ids: list[int]
    bounds: tuple[float, float, float, float] | None


class PointOrigin(BaseModel):
    """An explicit WGS84 search origin."""

    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["point"]
    longitude: float = Field(ge=2.5, le=15)
    latitude: float = Field(ge=4, le=14)


class AssetOrigin(BaseModel):
    """A DSS identifier resolved to one scoped register row."""

    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["asset"]
    asset_id: FilterValue


class HubOrigin(BaseModel):
    """A requested hub origin, pending authoritative hub coordinates."""

    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["hub"]
    business_hub_id: FilterValue


class ProximitySpec(MapFilterSpec):
    """Search targets within a radius, or retrieve the nearest targets."""

    origin: Annotated[PointOrigin | AssetOrigin | HubOrigin, Field(discriminator="kind")]
    radius_metres: float | None = Field(default=None, gt=0, le=100_000)


class ProximityRow(BaseModel):
    """A scoped target row and its geodesic distance in metres."""

    row_id: int
    distance_metres: float = Field(ge=0, allow_inf_nan=False)


class ProximityMatches(BaseModel):
    """Counts for eligible targets plus bounded nearest rows."""

    eligible: int
    mappable: int
    total_matches: int
    rows: list[ProximityRow]


class OriginUnavailable(ValueError):
    """The origin is missing, unmappable or ambiguous in the source."""


QualityCheck = Literal[
    "missing_fields",
    "duplicate_ids",
    "invalid_coordinates",
    "inconsistent_classifications",
    "incomplete_survey",
    "register_integrity",
]
QUALITY_RULES: dict[QualityCheck, tuple[str, ...]] = {
    "missing_fields": ("missing_mandatory",),
    "duplicate_ids": ("duplicate_asset_id",),
    "invalid_coordinates": (
        "coordinate_invalid",
        "coordinate_zero",
        "coordinate_swapped",
        "coordinate_out_of_bounds",
    ),
    "inconsistent_classifications": (
        "status_invalid",
        "condition_unknown",
        "condition_shifted_entry",
        "metering_unknown",
        "metering_number_conflict",
        "voltage_unknown",
        "voltage_asset_type_mismatch",
    ),
    "incomplete_survey": ("missing_mandatory", "feeder_id_missing", "hub_id_invalid"),
    "register_integrity": (
        "missing_mandatory",
        "duplicate_asset_id",
        "coordinate_invalid",
        "coordinate_zero",
        "coordinate_swapped",
        "coordinate_out_of_bounds",
    ),
}


class QualitySpec(MapFilterSpec):
    """Select a documented check family and scoped register predicates."""

    check: QualityCheck


class QualityMatches(BaseModel):
    """Rule counts and sampled register row IDs."""

    eligible: int
    affected: int
    rule_counts: dict[str, int]
    row_ids: list[int]


def _conditions(filters: list[Predicate], v1_states: tuple[str, ...]) -> list[ColumnElement[bool]]:
    if not v1_states:
        raise ValueError("V1 scope is required")
    conditions: list[ColumnElement[bool]] = [AssetDss.state.in_(v1_states)]
    for predicate in filters:
        values = predicate.values
        if predicate.field == "state":
            values = [value.upper() for value in values]
            if any(value not in v1_states for value in values):
                raise ScopeError("State is outside the configured V1 scope")
        column = DIMENSIONS[predicate.field]
        if predicate.operator == "eq":
            if len(values) != 1:
                raise ValueError("Equality requires one value")
            conditions.append(column == values[0])
        else:
            conditions.append(column.in_(values))
    return conditions


def build_query(spec: QuerySpec, v1_states: tuple[str, ...]) -> Select[Any]:
    """Compile a typed specification into a parameterized SQLAlchemy statement."""

    if spec.group_by is not None and spec.aggregate is None:
        raise ValueError("Grouping requires an aggregate")
    conditions = _conditions(spec.filters, v1_states)

    if spec.aggregate is None:
        return (
            select(
                AssetDss.id.label("row_id"),
                *DIMENSIONS.values(),
                func.count().over().label("_total"),
            )
            .where(*conditions)
            .order_by(AssetDss.id)
            .limit(spec.limit)
        )
    eligible = func.count()
    used: ColumnElement[Any] = eligible
    value: ColumnElement[Any] = eligible
    if spec.aggregate == "sum_recorded_rating":
        positive = AssetDss.rating_mva_unconfirmed > 0
        value = func.sum(AssetDss.rating_mva_unconfirmed).filter(positive)
        used = func.count().filter(positive)
    metrics = (value.label("value"), used.label("used"), eligible.label("eligible"))
    if spec.group_by is None:
        return select(*metrics).select_from(AssetDss).where(*conditions).limit(spec.limit)
    group = DIMENSIONS[spec.group_by]
    return (
        select(
            group.label("group"),
            *metrics,
            func.sum(eligible).over().label("_total"),
            func.sum(used).over().label("_used"),
            func.count().over().label("_groups"),
        )
        .where(*conditions)
        .group_by(group)
        .order_by(value.desc().nulls_last(), group.asc().nulls_last())
        .limit(spec.limit)
    )


class ReadOnlyQueryRunner:
    """Execute only typed DSS queries with a dedicated database identity."""

    def __init__(self, engine: Engine, settings: Settings) -> None:
        self.engine = engine
        self.settings = settings

    @classmethod
    def from_settings(cls, settings: Settings) -> "ReadOnlyQueryRunner":
        """Require explicit Copilot credentials and never fall back to the API login."""

        if not settings.copilot_database_url:
            raise RuntimeError("COPILOT_DATABASE_URL is required")
        return cls(
            create_database_engine(settings.copilot_database_url.get_secret_value()), settings
        )

    def execute(self, spec: QuerySpec) -> list[dict[str, Any]]:
        """Apply a transaction statement timeout and fail closed on excess privileges."""

        statement = build_query(spec, self.settings.v1_states)
        with self._session() as session:
            return [dict(row) for row in session.execute(statement).mappings()]

    def map_filter(self, spec: MapFilterSpec) -> MapMatches:
        """Count all matches and return valid geometry bounds with capped row IDs."""

        conditions = _conditions(spec.filters, self.settings.v1_states)
        geom = AssetDss.geom
        x, y = func.ST_X(geom), func.ST_Y(geom)
        with self._session() as session:
            stats = session.execute(
                select(
                    func.count(),
                    func.count(geom),
                    func.min(x),
                    func.min(y),
                    func.max(x),
                    func.max(y),
                ).where(*conditions)
            ).one()
            ids = list(
                session.scalars(
                    select(AssetDss.id)
                    .where(*conditions, geom.is_not(None))
                    .order_by(AssetDss.id)
                    .limit(spec.limit)
                )
            )
        return MapMatches(
            total=stats[0],
            mappable=stats[1],
            row_ids=ids,
            bounds=(stats[2], stats[3], stats[4], stats[5]) if stats[1] else None,
        )

    def proximity(self, spec: ProximitySpec) -> ProximityMatches:
        """Rank valid targets by PostGIS geodesic distance."""

        states = self.settings.v1_states
        conditions = _conditions(spec.filters, states)
        geom = AssetDss.geom
        if isinstance(spec.origin, HubOrigin):
            raise OriginUnavailable(
                "Hub coordinates are unavailable. Supply a point or DSS asset ID."
            )
        with self._session() as session:
            if isinstance(spec.origin, AssetOrigin):
                origins = session.execute(
                    select(AssetDss.id, func.ST_X(geom), func.ST_Y(geom))
                    .where(AssetDss.state.in_(states), AssetDss.asset_id == spec.origin.asset_id)
                    .limit(2)
                ).all()
                if len(origins) != 1 or origins[0][1] is None or origins[0][2] is None:
                    raise OriginUnavailable("Use a unique V1 asset ID with valid coordinates.")
                origin_id, longitude, latitude = origins[0]
                conditions.append(AssetDss.id != origin_id)
            else:
                longitude, latitude = spec.origin.longitude, spec.origin.latitude
            point = geography_point(longitude, latitude)
            location = func.geography(geom)
            eligible, mappable = session.execute(
                select(func.count(), func.count(geom)).where(*conditions)
            ).one()
            conditions.append(geom.is_not(None))
            if spec.radius_metres is not None:
                conditions.append(func.ST_DWithin(location, point, spec.radius_metres))
            distance = func.ST_Distance(location, point).label("distance_metres")
            result = (
                session.execute(
                    select(
                        AssetDss.id.label("row_id"), distance, func.count().over().label("total")
                    )
                    .where(*conditions)
                    .order_by(distance, AssetDss.id)
                    .limit(spec.limit)
                )
                .mappings()
                .all()
            )
        return ProximityMatches(
            eligible=eligible,
            mappable=mappable,
            total_matches=result[0]["total"] if result else 0,
            rows=[ProximityRow.model_validate(dict(row)) for row in result],
        )

    def inspect_quality(self, spec: QualitySpec) -> QualityMatches:
        """Read recorded flags and count distinct matching register rows."""

        filters = _conditions(spec.filters, self.settings.v1_states)
        issue = DataQualityIssue
        join = (issue.ingest_batch_id == AssetDss.ingest_batch_id) & (
            issue.source_row == AssetDss.source_row
        )
        selected = (
            select(AssetDss.id.label("row_id"), issue.rule_id)
            .join(issue, join)
            .where(*filters, issue.rule_id.in_(QUALITY_RULES[spec.check]))
            .cte()
        )
        with self._session() as session:
            eligible = session.scalar(select(func.count()).select_from(AssetDss).where(*filters))
            affected = session.scalar(select(func.count(func.distinct(selected.c.row_id))))
            counts = session.execute(
                select(selected.c.rule_id, func.count()).group_by(selected.c.rule_id)
            ).all()
            ids = list(
                session.scalars(
                    select(selected.c.row_id)
                    .distinct()
                    .order_by(selected.c.row_id)
                    .limit(spec.limit)
                )
            )
        return QualityMatches(
            eligible=eligible or 0,
            affected=affected or 0,
            rule_counts={rule: count for rule, count in counts},
            row_ids=ids,
        )

    @contextmanager
    def _session(self) -> Iterator[Session]:
        with Session(self.engine) as session, session.begin():
            session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
            session.execute(
                select(
                    func.set_config(
                        "statement_timeout", str(self.settings.copilot_query_timeout_ms), True
                    )
                )
            )
            authorized = session.scalar(
                text("""
                SELECT EXISTS (
                    SELECT 1 FROM pg_roles
                    WHERE rolname = current_user
                    AND NOT (rolsuper OR rolcreaterole OR rolcreatedb
                             OR rolbypassrls OR rolreplication)
                )
                AND pg_has_role(current_user, 'ibedc_copilot_reader', 'USAGE')
                AND NOT has_any_column_privilege(current_user, 'public.asset_dss', 'INSERT,UPDATE')
                AND NOT has_table_privilege(current_user, 'public.asset_dss', 'DELETE,TRUNCATE')
                AND NOT has_any_column_privilege(current_user, 'public.staging_dss_raw', 'SELECT')
                AND NOT has_column_privilege(
                    current_user, 'public.asset_dss', 'raw_record', 'SELECT'
                )
            """)
            )
            if authorized is not True:
                raise PermissionError("Copilot database role has not been configured safely")
            yield session
