"""Request ID propagation and structured access logging."""

import logging
import re
from time import perf_counter
from uuid import uuid4

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.audit import record_request

_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
logger = logging.getLogger("ibedc.api.request")


def _request_id_from(request: Request) -> str:
    candidate = request.headers.get("x-request-id", "")
    if _REQUEST_ID_PATTERN.fullmatch(candidate):
        return candidate
    return str(uuid4())


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Attach a request ID and emit one structured completion event."""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Log request metadata while excluding bodies, query values, and secrets."""

        request_id = _request_id_from(request)
        request.state.audit_request_ref = uuid4().hex
        started_at = perf_counter()
        response = await call_next(request)
        await record_request(request, response.status_code)
        duration_ms = round((perf_counter() - started_at) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers.setdefault("Referrer-Policy", "same-origin")
        if request.url.path.startswith("/api/v1/") and "Cache-Control" not in response.headers:
            response.headers["Cache-Control"] = "private, no-store"
        logger.info(
            "request_completed",
            extra={
                "request_id": request.state.audit_request_ref,
                "method": request.method,
                "path": getattr(request.scope.get("route"), "path", "unmatched"),
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response
