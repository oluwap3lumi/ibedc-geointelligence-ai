"""FastAPI application factory and health endpoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api.v1.router import router as api_v1_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.request_logging import RequestLoggingMiddleware


class HealthResponse(BaseModel):
    """Stable response contract for liveness checks."""

    status: str
    service: str
    environment: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API from validated settings for runtime and tests."""

    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings)

    application = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
    )
    application.dependency_overrides[get_settings] = lambda: resolved_settings
    application.add_middleware(RequestLoggingMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
    application.include_router(api_v1_router)

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        """Report process liveness without disclosing configuration or data."""

        return HealthResponse(
            status="ok",
            service="api",
            environment=resolved_settings.app_env,
        )

    return application


app = create_app()
