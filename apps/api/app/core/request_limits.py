"""Bound sensitive requests before validation and cap repeated calls per peer."""

from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class PeerLimit:
    """A bounded, process-local request budget per minute."""

    def __init__(self, requests_per_minute: int, detail: str) -> None:
        self.limit = requests_per_minute
        self.detail = detail
        self.window = -1
        self.counts: dict[str, int] = {}
        self.lock = Lock()

    def check(self, request: Request) -> None:
        """Consume a slot for the peer seen by the application server."""
        peer = request.client.host if request.client else "unknown"
        with self.lock:
            now = monotonic()
            window = int(now // 60)
            if window != self.window:
                self.window = window
                self.counts.clear()
            count = self.counts.get(peer, 0)
            if count >= self.limit or (peer not in self.counts and len(self.counts) >= 1024):
                raise HTTPException(
                    429,
                    self.detail,
                    headers={"Retry-After": str(60 - int(now % 60))},
                )
            self.counts[peer] = count + 1


BODY_LIMITS = {
    "/api/v1/auth/login": 8 * 1024,
    "/api/v1/copilot/chat": 32 * 1024,
    "/api/v1/copilot/reset": 1024,
    "/api/v1/copilot/reports": 6 * 1024 * 1024,
}


class RequestBodyLimit:
    """Keep oversized or chunked request bodies out of JSON parsing."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        limit = BODY_LIMITS.get(scope["path"])
        if limit is None:
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > limit:
                response = JSONResponse({"detail": "Request body is too large"}, status_code=413)
                await response(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        pending: Message | None = {"type": "http.request", "body": bytes(body), "more_body": False}

        async def replay() -> Message:
            nonlocal pending
            if pending is not None:
                first, pending = pending, None
                return first
            return await receive()

        await self.app(scope, replay, send)
