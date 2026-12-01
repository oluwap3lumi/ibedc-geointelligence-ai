"""Development-only SSE foundation for the governed Copilot."""

import asyncio
import json
import logging
import re
import secrets
from collections import OrderedDict
from collections.abc import AsyncIterator
from time import monotonic
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel, StringConstraints

from app.ai.envelopes import FinalMessage, ToolEnvelope, ToolUI
from app.ai.llm import FunctionTool, LLMClient, Message
from app.ai.prompts.v1 import FOUNDATION_INSTRUCTIONS, POLICY
from app.ai.query_builder import OriginUnavailable, ScopeError
from app.ai.tools.asset_query import ASSET_QUERY, AssetQueryRunner, run_asset_query
from app.ai.tools.chart_generator import CHART_GENERATOR, run_chart_generator
from app.ai.tools.data_quality_inspector import (
    DATA_QUALITY_INSPECTOR,
    QualityRunner,
    run_data_quality_inspector,
)
from app.ai.tools.gis_map_filter import GIS_MAP_FILTER, MapFilterRunner, run_gis_map_filter
from app.ai.tools.report_builder import (
    REPORT_BUILDER,
    ReportDefinition,
    ReportRequest,
    run_report_builder,
)
from app.ai.tools.spatial_proximity import SPATIAL_PROXIMITY, ProximityRunner, run_spatial_proximity
from app.core.audit import record_event
from app.core.auth import EXPORT_ROLES, Authenticated, require_analyst
from app.services.report_exports import MIME_TYPES, ReportExportStore
from app.services.report_snapshot import MapSnapshotInput, validate_snapshot

COOKIE = "ibedc_copilot_session"
FALLBACK = "I couldn't determine that from the available data."
logger = logging.getLogger("ibedc.copilot")
LOADING_REQUEST = re.compile(
    r"\b(transformer loading|percentage loading|loading percentage|loading\s*%)", re.I
)
DEMO_REQUEST = re.compile(
    r"\b(demo|demonstration)\s+(?:map\s+)?(?:layer|route|network|feeder)", re.I
)


class ChatInput(BaseModel):
    """Validated message for the current browser conversation."""

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    regenerate: bool = False


class StandaloneReportRequest(ReportRequest):
    """Report form input with a separate browser-only image field."""

    map_snapshot: MapSnapshotInput | None = None


def event(name: str, payload: dict[str, object]) -> str:
    """Encode a single server-sent event."""

    return f"event: {name}\ndata: {json.dumps(payload)}\n\n"


def _prepare_report(
    arguments: str,
    runner: AssetQueryRunner,
    states: tuple[str, ...],
    snapshot_date: str,
    export_store: ReportExportStore | None,
    owner: str,
    map_snapshot: MapSnapshotInput | None = None,
) -> tuple[ToolEnvelope, ToolEnvelope]:
    snapshot = validate_snapshot(map_snapshot) if map_snapshot is not None else None
    source, report = run_report_builder(arguments, runner, states, snapshot_date)
    if export_store is None or report.ui is None or report.ui.export is None:
        return source, report
    export = report.ui.export
    definition = ReportDefinition.model_validate_json(json.dumps(export["definition"]))
    if snapshot is not None and definition.format != "pdf":
        raise ValueError("Map snapshots are supported in PDF reports")
    download = export_store.generate(definition, source, owner, snapshot)
    label = "Excel" if definition.format == "xlsx" else "PDF"
    report.summary = f"{label} report ready to download. {source.summary}"
    report.ui = ToolUI(
        export={
            **export,
            "status": "ready",
            "download": download.model_dump(mode="json"),
            "includes_map_snapshot": snapshot is not None,
        }
    )
    return source, report


async def complete_turn(
    client: LLMClient,
    messages: list[Message],
    runner: AssetQueryRunner | None,
    states: tuple[str, ...],
    map_runner: MapFilterRunner | None = None,
    proximity_runner: ProximityRunner | None = None,
    quality_runner: QualityRunner | None = None,
    snapshot_date: str = "",
    export_store: ReportExportStore | None = None,
    owner: str = "",
    can_export: bool = False,
    audit_request: Request | None = None,
) -> FinalMessage:
    """Dispatch at most one validated tool and render its evidence locally."""

    if runner is None:
        reply = await client.respond(messages, instructions=FOUNDATION_INSTRUCTIONS)
        return FinalMessage(text=FALLBACK if reply.calls else reply.text.strip()[:4000] or FALLBACK)
    question = messages[-1].content
    if LOADING_REQUEST.search(question):
        return FinalMessage(
            text=f"{FALLBACK} Recorded loading coverage is too sparse for system-wide analysis."
        )
    if DEMO_REQUEST.search(question):
        return FinalMessage(
            text="Demo feeder routes and connectivity are illustrative. "
            "They are excluded from register evidence."
        )
    tools: tuple[FunctionTool, ...] = (ASSET_QUERY, CHART_GENERATOR)
    if snapshot_date and can_export:
        tools = (*tools, REPORT_BUILDER)
    if map_runner is not None:
        tools = (*tools, GIS_MAP_FILTER)
    if proximity_runner is not None:
        tools = (*tools, SPATIAL_PROXIMITY)
    if quality_runner is not None:
        tools = (*tools, DATA_QUALITY_INSPECTOR)
    reply = await client.respond(messages, instructions=POLICY, tools=tools)
    if len(reply.calls) != 1:
        if reply.calls and audit_request is not None:
            await record_event(audit_request, "tool", "/api/v1/copilot/chat", 422)
        return FinalMessage(text=FALLBACK)
    call = reply.calls[0]
    source = None
    audit_status = 422
    audit_count = None
    try:
        if call.name == ASSET_QUERY.name:
            envelope = await asyncio.to_thread(run_asset_query, call.arguments, runner, states)
        elif call.name == CHART_GENERATOR.name:
            source, envelope = await asyncio.to_thread(
                run_chart_generator, call.arguments, runner, states
            )
        elif call.name == REPORT_BUILDER.name and snapshot_date and can_export:
            source, envelope = await asyncio.to_thread(
                _prepare_report, call.arguments, runner, states, snapshot_date, export_store, owner
            )
        elif call.name == GIS_MAP_FILTER.name and map_runner is not None:
            envelope = await asyncio.to_thread(
                run_gis_map_filter, call.arguments, map_runner, states
            )
        elif call.name == SPATIAL_PROXIMITY.name and proximity_runner is not None:
            envelope = await asyncio.to_thread(
                run_spatial_proximity, call.arguments, proximity_runner, states
            )
        elif call.name == DATA_QUALITY_INSPECTOR.name and quality_runner is not None:
            envelope = await asyncio.to_thread(
                run_data_quality_inspector, call.arguments, quality_runner, states
            )
        else:
            if call.name == REPORT_BUILDER.name and not can_export:
                audit_status = 403
            return FinalMessage(text=FALLBACK)
        audit_status = 200
        audit_count = envelope.evidence.row_count
    except ScopeError:
        return FinalMessage(text=f"The V1 register covers {', '.join(states)}.")
    except OriginUnavailable as error:
        return FinalMessage(text=str(error))
    except ValueError:
        return FinalMessage(text=FALLBACK)
    except Exception:
        audit_status = 503
        raise
    finally:
        if audit_request is not None:
            await record_event(
                audit_request,
                "tool",
                "/api/v1/copilot/chat",
                audit_status,
                tool=call.name,
                row_count=audit_count,
            )
    return FinalMessage(
        text=f"{envelope.summary} {envelope.evidence.query_spec}. "
        f"{envelope.evidence.coverage.note}",
        envelopes=[source, envelope] if source is not None else [envelope],
    )


def create_chat_router(
    client: LLMClient | None,
    timeout: float,
    runner: AssetQueryRunner | None = None,
    states: tuple[str, ...] = (),
    map_runner: MapFilterRunner | None = None,
    proximity_runner: ProximityRunner | None = None,
    quality_runner: QualityRunner | None = None,
    snapshot_date: str = "",
    export_store: ReportExportStore | None = None,
    requests_per_minute: int = 20,
) -> APIRouter:
    """Build an isolated, bounded conversation store for one app instance."""

    router = APIRouter(prefix="/api/v1/copilot")
    histories: OrderedDict[str, list[Message]] = OrderedDict()
    active: set[str] = set()
    rate_window = -1
    rate_counts: dict[str, int] = {}

    def enforce_rate_limit(request: Request) -> None:
        nonlocal rate_window
        now = monotonic()
        window = int(now // 60)
        if window != rate_window:
            rate_window = window
            rate_counts.clear()
        peer = request.client.host if request.client is not None else "unknown"
        count = rate_counts.get(peer, 0)
        if count >= requests_per_minute or (peer not in rate_counts and len(rate_counts) >= 1024):
            raise HTTPException(
                429,
                "Copilot request limit reached",
                headers={"Retry-After": str(max(1, 60 - int(now % 60)))},
            )
        rate_counts[peer] = count + 1

    def check_origin(request: Request) -> None:
        origin = request.headers.get("origin")
        if origin and origin not in request.app.state.copilot_origins:
            raise HTTPException(403, "Origin is not allowed")

    def attach_session(response: Response, request: Request, session_id: str) -> None:
        response.set_cookie(
            COOKIE,
            session_id.rsplit(".", 1)[-1],
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="strict",
            max_age=3600,
            path="/api/v1/copilot",
        )

    def remember(session_id: str, history: list[Message]) -> None:
        histories[session_id] = history[-12:]
        histories.move_to_end(session_id)
        while len(histories) > 100:
            evicted = next(key for key in histories if key not in active)
            del histories[evicted]

    @router.post("/reports", tags=["reports"], dependencies=[Depends(require_analyst)])
    async def generate_report(
        body: StandaloneReportRequest,
        request: Request,
        response: Response,
        identity: Authenticated,
    ) -> ToolEnvelope:
        """Generate a governed report without invoking a model."""

        check_origin(request)
        if runner is None or export_store is None or not snapshot_date:
            raise HTTPException(503, "Reports are unavailable in this environment")
        enforce_rate_limit(request)
        if len(active) >= 8:
            raise HTTPException(429, "Report service is busy")
        existing = f"{identity.session_id}.{request.cookies.get(COOKIE, '')}"
        if existing in active:
            raise HTTPException(409, "A session request is already running")
        session_id = existing
        if existing not in histories:
            session_id = f"{identity.session_id}.{secrets.token_urlsafe(32)}"
        active.add(session_id)
        try:
            _, report = await asyncio.wait_for(
                asyncio.to_thread(
                    _prepare_report,
                    body.model_dump_json(exclude={"map_snapshot"}),
                    runner,
                    states,
                    snapshot_date,
                    export_store,
                    session_id,
                    body.map_snapshot,
                ),
                timeout=timeout,
            )
        except ValueError as error:
            raise HTTPException(422, "Report filters or map snapshot are invalid") from error
        except TimeoutError as error:
            raise HTTPException(504, "Report generation timed out") from error
        except Exception as error:
            raise HTTPException(503, "Report generation failed") from error
        finally:
            active.discard(session_id)
        remember(session_id, histories.get(session_id, []))
        attach_session(response, request, session_id)
        request.state.audit_row_count = report.evidence.row_count
        response.headers["Cache-Control"] = "no-store"
        return report

    @router.get(
        "/exports/{token}",
        response_class=FileResponse,
        tags=["copilot"],
        dependencies=[Depends(require_analyst)],
    )
    async def download(token: str, request: Request, identity: Authenticated) -> FileResponse:
        """Deliver a valid private report download for the owning session."""

        owner = f"{identity.session_id}.{request.cookies.get(COOKIE, '')}"
        if export_store is None or owner not in histories:
            raise HTTPException(404, "Export unavailable")
        path = await asyncio.to_thread(export_store.resolve, token, owner)
        if path is None:
            raise HTTPException(404, "Export unavailable")
        extension = path.suffix[1:]
        return FileResponse(
            path,
            media_type=MIME_TYPES[extension],
            filename=f"ibedc-dss-report.{extension}",
            headers={"Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer"},
        )

    @router.post("/reset", status_code=204, tags=["copilot"])
    async def reset(request: Request, identity: Authenticated) -> Response:
        """Clear only the requesting browser's conversation."""

        check_origin(request)
        enforce_rate_limit(request)
        session_id = f"{identity.session_id}.{request.cookies.get(COOKIE, '')}"
        if session_id in active:
            raise HTTPException(409, "A conversation turn is already running")
        histories.pop(session_id, None)
        response = Response(status_code=204, headers={"Cache-Control": "no-store"})
        response.delete_cookie(
            COOKIE,
            path="/api/v1/copilot",
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="strict",
        )
        return response

    @router.post("/chat", response_class=StreamingResponse, tags=["copilot"])
    async def chat(body: ChatInput, request: Request, identity: Authenticated) -> StreamingResponse:
        """Stream a completed answer or a sanitized failure."""

        if client is None:
            raise HTTPException(503, "Copilot development endpoint is disabled")
        if len(active) >= 8:
            raise HTTPException(429, "Copilot is busy")
        check_origin(request)
        enforce_rate_limit(request)
        session_id = f"{identity.session_id}.{request.cookies.get(COOKIE, '')}"
        if session_id in active:
            raise HTTPException(409, "A conversation turn is already running")
        if session_id not in histories:
            session_id = f"{identity.session_id}.{secrets.token_urlsafe(32)}"
        history = histories.get(session_id, [])
        if body.regenerate:
            if (
                len(history) < 2
                or history[-2].role != "user"
                or history[-2].content != body.message
            ):
                raise HTTPException(409, "No matching last turn to regenerate")
            history = history[:-2]
        messages = [
            *history,
            Message(role="user", content=body.message),
        ]
        active.add(session_id)

        async def stream() -> AsyncIterator[str]:
            task = asyncio.create_task(
                complete_turn(
                    client,
                    messages,
                    runner,
                    states,
                    map_runner,
                    proximity_runner,
                    quality_runner if identity.role in EXPORT_ROLES else None,
                    snapshot_date,
                    export_store,
                    session_id,
                    can_export=identity.role in EXPORT_ROLES,
                    audit_request=request,
                )
            )
            try:
                yield event("ready", {})
                async with asyncio.timeout(timeout):
                    while not task.done():
                        await asyncio.wait({task}, timeout=0.25)
                        if await request.is_disconnected():
                            return
                    final = task.result()
                for envelope in final.envelopes:
                    if envelope.ui and envelope.ui.export and envelope.ui.export.get("download"):
                        await record_event(
                            request,
                            "export_create",
                            "/api/v1/copilot/chat",
                            200,
                            tool=envelope.tool,
                            row_count=envelope.evidence.row_count,
                        )
                    logger.info(
                        "copilot_tool_completed",
                        extra={
                            "tool": envelope.tool,
                            "row_count": envelope.evidence.row_count,
                        },
                    )
                history_text = (
                    "A scoped register result was displayed." if final.envelopes else final.text
                )
                remember(
                    session_id,
                    [
                        *messages,
                        Message(role="assistant", content=history_text),
                    ],
                )
                yield event("final", final.model_dump(mode="json"))
            except TimeoutError:
                yield event("error", {"message": "Copilot timed out"})
            except Exception:
                yield event("error", {"message": "Copilot could not complete this turn"})
            finally:
                active.discard(session_id)
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

        response = StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )
        attach_session(response, request, session_id)
        return response

    return router
