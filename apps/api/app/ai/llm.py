"""Typed boundary for Responses-compatible model providers."""

from collections import deque
from collections.abc import Iterable
from typing import Any, Literal, Protocol

from httpx2 import AsyncClient
from pydantic import BaseModel


class Message(BaseModel):
    """A bounded conversation message."""

    role: Literal["user", "assistant"]
    content: str


class FunctionCall(BaseModel):
    """An untrusted function request from the model."""

    type: Literal["function_call"]
    name: str
    call_id: str
    arguments: str


class ModelReply(BaseModel):
    """Text and pending function requests extracted from a response."""

    text: str
    calls: list[FunctionCall]


class FunctionTool(BaseModel):
    """Flat Responses tool declaration with server-side argument validation."""

    type: Literal["function"] = "function"
    name: str
    description: str
    parameters: dict[str, Any]
    strict: bool = False


class LLMClient(Protocol):
    """Generate a turn through a configured provider."""

    async def respond(
        self, messages: list[Message], *, instructions: str, tools: tuple[FunctionTool, ...] = ()
    ) -> ModelReply:
        """Return a completed provider response."""
        ...


class OpenAIResponsesClient:
    """Call the Responses HTTP API with provider storage disabled."""

    def __init__(
        self, api_key: str, model: str, timeout: float, temperature: float | None = None
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.temperature = temperature

    async def respond(
        self, messages: list[Message], *, instructions: str, tools: tuple[FunctionTool, ...] = ()
    ) -> ModelReply:
        """Extract output text and function calls from completed output items."""

        payload: dict[str, Any] = {
            "model": self.model,
            "instructions": instructions,
            "input": [message.model_dump() for message in messages],
            "store": False,
            "max_output_tokens": 800,
        }
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if tools:
            payload["tools"] = [tool.model_dump() for tool in tools]
            payload["parallel_tool_calls"] = False
        async with AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            response.raise_for_status()
            body = response.json()
        if body.get("status") != "completed":
            raise ValueError("Provider did not complete the response")
        calls = []
        text: list[str] = []
        for item in body["output"]:
            if item["type"] == "function_call":
                calls.append(FunctionCall.model_validate(item))
            elif item["type"] == "message":
                text.extend(
                    part["text"] for part in item["content"] if part["type"] == "output_text"
                )
        return ModelReply(text="\n".join(text), calls=calls)


class FakeLLMClient:
    """Return scripted replies and capture inputs for offline tests."""

    def __init__(self, replies: Iterable[ModelReply]) -> None:
        self.replies = deque(replies)
        self.requests: list[list[Message]] = []

    async def respond(
        self, messages: list[Message], *, instructions: str, tools: tuple[FunctionTool, ...] = ()
    ) -> ModelReply:
        """Return the next scripted reply."""

        self.requests.append(list(messages))
        return self.replies.popleft()
