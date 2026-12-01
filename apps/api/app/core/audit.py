"""Persistent audit records without prompts, credentials or record values."""

import hashlib
import logging
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.auth import Identity, Role, require_admin
from app.db.models import AuditEvent

Action = Literal["login", "query", "tool", "export_create", "export_download", "audit_read"]
logger = logging.getLogger("ibedc.audit")

REQUEST_ACTIONS: dict[tuple[str, str], Action] = {
    ("POST", "/api/v1/auth/login"): "login",
    ("POST", "/api/v1/copilot/reports"): "export_create",
    ("GET", "/api/v1/copilot/exports/{token}"): "export_download",
    ("GET", "/api/v1/assets/export.csv"): "export_download",
    ("GET", "/api/v1/admin/audit"): "audit_read",
}
FILTER_NAMES = frozenset(
    {
        "state",
        "region",
        "business_hub_id",
        "feeder_id",
        "status",
        "condition",
        "voltage_level",
        "feeder_pillar_metering",
        "search",
        "severity",
        "rule_id",
        "xmin",
        "xmax",
        "ymin",
        "ymax",
        "longitude",
        "latitude",
        "radius_metres",
    }
)
TOOL_NAMES = frozenset(
    {
        "asset_query",
        "gis_map_filter",
        "spatial_proximity",
        "data_quality_inspector",
        "chart_generator",
        "report_builder",
    }
)


class AuditEntry(BaseModel):
    """The persisted metadata available to an administrator."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    occurred_at: datetime
    request_ref: str
    session_ref: str | None
    actor_role: str | None
    action: str
    endpoint: str
    status_code: int
    tool: str | None
    row_count: int | None
    filters: list[str]


class AuditPage(BaseModel):
    """A bounded page with a cursor for older events."""

    events: list[AuditEntry]
    next_before: int | None


class AuditStore:
    """Append and read records through a connection separate from the Copilot reader."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def append(self, entry: AuditEvent) -> None:
        """Commit a single event without sharing the analytical transaction."""
        with Session(self.engine) as session, session.begin():
            session.add(entry)

    def page(
        self,
        action: Action | None,
        actor_role: Role | None,
        before: int | None,
        limit: int,
    ) -> AuditPage:
        """Read events newest first, with optional action, role and cursor filters."""
        statement = select(AuditEvent)
        if action is not None:
            statement = statement.where(AuditEvent.action == action)
        if actor_role is not None:
            statement = statement.where(AuditEvent.actor_role == actor_role)
        if before is not None:
            statement = statement.where(AuditEvent.id < before)
        with Session(self.engine) as session:
            rows = list(session.scalars(statement.order_by(AuditEvent.id.desc()).limit(limit + 1)))
            return AuditPage(
                events=[AuditEntry.model_validate(event) for event in rows[:limit]],
                next_before=rows[limit - 1].id if len(rows) > limit else None,
            )


async def record_event(
    request: Request,
    action: Action,
    endpoint: str,
    status_code: int,
    *,
    tool: str | None = None,
    row_count: int | None = None,
) -> None:
    """Persist only controlled metadata under an internally generated request reference."""
    store: AuditStore | None = request.app.state.audit_store
    if store is None:
        return
    identity: Identity | None = getattr(request.state, "audit_identity", None)
    session_ref = (
        hashlib.sha256(identity.session_id.encode()).hexdigest()[:24] if identity else None
    )
    filters = sorted(FILTER_NAMES.intersection(request.query_params))
    state = request.query_params.get("state", "").upper()
    if "state" in filters and state in {"OYO", "OGUN", "KWARA"}:
        filters[filters.index("state")] = f"state={state}"
    try:
        await run_in_threadpool(
            store.append,
            AuditEvent(
                request_ref=request.state.audit_request_ref,
                session_ref=session_ref,
                actor_role=identity.role if identity else None,
                action=action,
                endpoint=endpoint,
                status_code=status_code,
                tool=tool if tool in TOOL_NAMES else None,
                row_count=row_count,
                filters=filters,
            ),
        )
    except SQLAlchemyError:
        logger.error("audit_event_persist_failed")


async def record_request(request: Request, status_code: int) -> None:
    """Log routed operations using route templates instead of raw paths."""
    endpoint = getattr(request.scope.get("route"), "path", "")
    action = REQUEST_ACTIONS.get((request.method, endpoint))
    if action is None and request.method == "GET" and endpoint.startswith("/api/v1/"):
        action = "query"
    if action is not None:
        await record_event(
            request,
            action,
            endpoint,
            status_code,
            row_count=getattr(request.state, "audit_row_count", None),
        )


def create_audit_router() -> APIRouter:
    """Build the admin-only audit listing endpoint."""
    router = APIRouter(
        prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)]
    )

    @router.get("/audit", response_model=AuditPage)
    def list_audit(
        request: Request,
        action: Action | None = None,
        actor_role: Role | None = None,
        before: Annotated[int | None, Query(ge=1)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> AuditPage:
        store: AuditStore | None = request.app.state.audit_store
        if store is None:
            raise HTTPException(503, "Audit storage is unavailable")
        try:
            return store.page(action, actor_role, before, limit)
        except SQLAlchemyError as error:
            logger.error("audit_event_read_failed")
            raise HTTPException(503, "Audit storage is unavailable") from error

    return router
