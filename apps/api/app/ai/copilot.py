"""Development-only SSE foundation for the governed Copilot."""

import asyncio
import json
import secrets
from collections import OrderedDict
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, StringConstraints

from app.ai.llm import LLMClient, Message

COOKIE = "ibedc_copilot_session"
INSTRUCTIONS = (
    "You are the IBEDC workspace guide. No analytical tools or register records are available. "
    "Do not provide asset facts, figures, estimates or operational advice. For data questions say "
    "you could not determine the answer from available data. Keep replies brief."
)


class ChatInput(BaseModel):
    """Validated message for the current browser conversation."""

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def event(name: str, payload: dict[str, object]) -> str:
    """Encode a single server-sent event."""

    return f"event: {name}\ndata: {json.dumps(payload)}\n\n"


def create_chat_router(client: LLMClient | None, timeout: float) -> APIRouter:
    """Build an isolated, bounded conversation store for one app instance."""

    router = APIRouter(prefix="/api/v1/copilot")
    histories: OrderedDict[str, list[Message]] = OrderedDict()
    active: set[str] = set()

    @router.post("/chat", response_class=StreamingResponse, tags=["copilot"])
    async def chat(body: ChatInput, request: Request) -> StreamingResponse:
        """Stream a completed answer or a sanitized failure."""

        if client is None:
            raise HTTPException(503, "Copilot development endpoint is disabled")
        if len(active) >= 8:
            raise HTTPException(429, "Copilot is busy")
        origin = request.headers.get("origin")
        if origin and origin not in request.app.state.copilot_origins:
            raise HTTPException(403, "Origin is not allowed")
        session_id = request.cookies.get(COOKIE, "")
        if session_id in active:
            raise HTTPException(409, "A conversation turn is already running")
        if session_id not in histories:
            session_id = secrets.token_urlsafe(32)
        messages = [
            *histories.get(session_id, []),
            Message(role="user", content=body.message),
        ]
        active.add(session_id)

        async def stream() -> AsyncIterator[str]:
            task = asyncio.create_task(client.respond(messages, instructions=INSTRUCTIONS))
            try:
                yield event("ready", {})
                async with asyncio.timeout(timeout):
                    while not task.done():
                        await asyncio.wait({task}, timeout=0.25)
                        if await request.is_disconnected():
                            return
                    reply = task.result()
                text = reply.text.strip()[:4000]
                if reply.calls or not text:
                    text = "I couldn't determine that from the available data."
                histories[session_id] = [*messages, Message(role="assistant", content=text)][-12:]
                histories.move_to_end(session_id)
                while len(histories) > 100:
                    histories.popitem(last=False)
                yield event("final", {"text": text, "envelopes": [], "suggested_followups": []})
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
        response.set_cookie(
            COOKIE,
            session_id,
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="strict",
            max_age=3600,
            path="/api/v1/copilot",
        )
        return response

    return router
