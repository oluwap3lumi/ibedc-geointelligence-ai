"""FastAPI application factory and health endpoint."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import create_engine

from app.ai.copilot import create_chat_router
from app.ai.llm import LLMClient, OpenAIResponsesClient
from app.ai.query_builder import ReadOnlyQueryRunner
from app.ai.tools.asset_query import AssetQueryRunner
from app.ai.tools.data_quality_inspector import QualityRunner
from app.ai.tools.gis_map_filter import MapFilterRunner
from app.ai.tools.spatial_proximity import ProximityRunner
from app.api.v1.router import router as api_v1_router
from app.core.audit import AuditStore, create_audit_router
from app.core.auth import DevSessions, authenticate, create_auth_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.request_limits import RequestBodyLimit
from app.core.request_logging import RequestLoggingMiddleware
from app.db.readiness import DatabaseReadiness
from app.services.report_exports import ReportExportStore


class HealthResponse(BaseModel):
    """Stable response contract for liveness checks."""

    status: str
    service: str
    environment: str


class ReadinessResponse(BaseModel):
    """Database and schema readiness without diagnostic details."""

    ready: bool


def create_app(
    settings: Settings | None = None,
    *,
    llm_client: LLMClient | None = None,
    asset_runner: AssetQueryRunner | None = None,
    map_runner: MapFilterRunner | None = None,
    proximity_runner: ProximityRunner | None = None,
    quality_runner: QualityRunner | None = None,
) -> FastAPI:
    """Build the API from validated settings for runtime and tests."""

    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings)
    export_store: ReportExportStore | None = None
    database_url = resolved_settings.database_url
    readiness = DatabaseReadiness(database_url.get_secret_value()) if database_url else None

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
        store = export_store
        if store is None:
            try:
                yield
            finally:
                if readiness is not None:
                    readiness.engine.dispose()
            return

        async def prune() -> None:
            await asyncio.to_thread(store.prune, resolved_settings.copilot_export_retention_seconds)

        await prune()
        stop = asyncio.Event()

        async def sweep() -> None:
            while not stop.is_set():
                try:
                    await asyncio.wait_for(
                        stop.wait(), timeout=resolved_settings.copilot_export_cleanup_seconds
                    )
                except TimeoutError:
                    await prune()

        cleanup = asyncio.create_task(sweep())
        try:
            yield
        finally:
            stop.set()
            await cleanup
            if readiness is not None:
                readiness.engine.dispose()

    application = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )

    @application.exception_handler(RequestValidationError)
    async def validate_request(request: Request, error: RequestValidationError) -> Response:
        if request.url.path == "/api/v1/auth/login":
            return JSONResponse({"detail": "Invalid sign-in request"}, status_code=422)
        return await request_validation_exception_handler(request, error)

    application.dependency_overrides[get_settings] = lambda: resolved_settings
    application.add_middleware(RequestBodyLimit)
    application.add_middleware(RequestLoggingMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
    development_auth = (
        resolved_settings.app_env in {"development", "test"}
        and resolved_settings.auth_mode == "dev"
    )
    provider = DevSessions(resolved_settings) if development_auth else None
    application.state.identity_provider = provider
    audit_url = resolved_settings.audit_database_url
    application.state.audit_store = (
        AuditStore(
            create_engine(
                audit_url.get_secret_value(),
                pool_pre_ping=True,
                pool_timeout=3,
                connect_args={"connect_timeout": 3, "options": "-c statement_timeout=2000"},
            )
        )
        if audit_url and audit_url.get_secret_value()
        else None
    )
    application.state.synthetic_auth = (
        settings is not None
        and resolved_settings.app_env == "test"
        and resolved_settings.auth_mode == "disabled"
    )
    application.include_router(create_auth_router(resolved_settings, provider))
    application.include_router(create_audit_router())
    application.include_router(api_v1_router, dependencies=[Depends(authenticate)])
    application.state.copilot_origins = frozenset(resolved_settings.cors_origins)
    if resolved_settings.app_env == "production":
        llm_client = None
        asset_runner = None
    elif (
        llm_client is None
        and resolved_settings.app_env == "development"
        and resolved_settings.copilot_enabled
        and resolved_settings.openai_api_key
        and resolved_settings.openai_model
    ):
        llm_client = OpenAIResponsesClient(
            resolved_settings.openai_api_key.get_secret_value(),
            resolved_settings.openai_model,
            resolved_settings.copilot_timeout_seconds,
            resolved_settings.openai_temperature,
        )
    can_load_reader = (
        resolved_settings.app_env == "development" and resolved_settings.copilot_enabled
    )
    if can_load_reader and asset_runner is None and resolved_settings.copilot_database_url:
        reader = ReadOnlyQueryRunner.from_settings(resolved_settings)
        asset_runner = reader
        map_runner = reader
        proximity_runner = reader
        quality_runner = reader
    if asset_runner is not None and resolved_settings.copilot_export_signing_key:
        export_store = ReportExportStore(
            Path(resolved_settings.copilot_export_dir),
            resolved_settings.copilot_export_signing_key.get_secret_value(),
        )
    application.include_router(
        create_chat_router(
            llm_client,
            resolved_settings.copilot_timeout_seconds,
            asset_runner,
            resolved_settings.v1_states,
            map_runner,
            proximity_runner,
            quality_runner,
            resolved_settings.data_snapshot_date,
            export_store,
            resolved_settings.copilot_requests_per_minute,
            resolved_settings.copilot_downloads_per_minute,
        ),
        dependencies=[Depends(authenticate)],
    )

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        """Report process liveness without disclosing configuration or data."""

        return HealthResponse(
            status="ok",
            service="api",
            environment=resolved_settings.app_env,
        )

    @application.get("/ready", response_model=ReadinessResponse, tags=["system"])
    def ready(response: Response) -> ReadinessResponse:
        """Require the runtime database and packaged migration heads."""
        available = readiness is not None and readiness.check()
        response.headers["Cache-Control"] = "no-store"
        if not available:
            response.status_code = 503
        return ReadinessResponse(ready=available)

    return application


app = create_app()
