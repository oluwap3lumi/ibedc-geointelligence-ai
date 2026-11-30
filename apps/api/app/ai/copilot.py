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

from app.ai.envelopes import FinalMessage
from app.ai.llm import LLMClient, Message
from app.ai.prompts.v1 import FOUNDATION_INSTRUCTIONS, POLICY
from app.ai.query_builder import ScopeError
from app.ai.tools.asset_query import ASSET_QUERY, AssetQueryRunner, run_asset_query

COOKIE = "ibedc_copilot_session"
FALLBACK = "I couldn't determine that from the available data."


class ChatInput(BaseModel):
    """Validated message for the current browser conversation."""

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def event(name: str, payload: dict[str, object]) -> str:
    """Encode a single server-sent event."""

    return f"event: {name}\ndata: {json.dumps(payload)}\n\n"


async def complete_turn(
    client: LLMClient,
    messages: list[Message],
    runner: AssetQueryRunner | None,
    states: tuple[str, ...],
) -> FinalMessage:
    """Dispatch at most one validated asset query and render its evidence locally."""

    if runner is None:
        reply = await client.respond(messages, instructions=FOUNDATION_INSTRUCTIONS)
        return FinalMessage(text=FALLBACK if reply.calls else reply.text.strip()[:4000] or FALLBACK)
    reply = await client.respond(messages, instructions=POLICY, tools=(ASSET_QUERY,))
    if len(reply.calls) != 1 or reply.calls[0].name != ASSET_QUERY.name:
        return FinalMessage(text=FALLBACK)
    try:
        envelope = await asyncio.to_thread(
            run_asset_query, reply.calls[0].arguments, runner, states
        )
    except ScopeError:
        return FinalMessage(text=f"The V1 register covers {', '.join(states)}.")
    except ValueError:
        return FinalMessage(text=FALLBACK)
    return FinalMessage(
        text=f"{envelope.summary} {envelope.evidence.query_spec}. "
        f"{envelope.evidence.coverage.note}",
        envelopes=[envelope],
    )


def create_chat_router(
    client: LLMClient | None,
    timeout: float,
    runner: AssetQueryRunner | None = None,
    states: tuple[str, ...] = (),
) -> APIRouter:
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
            task = asyncio.create_task(complete_turn(client, messages, runner, states))
            try:
                yield event("ready", {})
                async with asyncio.timeout(timeout):
                    while not task.done():
                        await asyncio.wait({task}, timeout=0.25)
                        if await request.is_disconnected():
                            return
                    final = task.result()
                history_text = (
                    "A scoped register result was displayed." if final.envelopes else final.text
                )
                histories[session_id] = [
                    *messages,
                    Message(role="assistant", content=history_text),
                ][-12:]
                histories.move_to_end(session_id)
                while len(histories) > 100:
                    histories.popitem(last=False)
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
