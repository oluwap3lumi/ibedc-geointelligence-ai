"""Offline checks for the Copilot session and SSE boundary."""

import asyncio

from fastapi.testclient import TestClient

from app.ai.envelopes import FinalMessage
from app.ai.llm import FakeLLMClient, FunctionCall, Message, ModelReply
from app.core.config import Settings
from app.main import create_app

CHAT = "/api/v1/copilot/chat"


def test_chat_is_disabled_by_default_and_in_production() -> None:
    fake = FakeLLMClient([])
    assert (
        TestClient(create_app(Settings())).post(CHAT, json={"message": "Help"}).status_code == 503
    )
    production = create_app(Settings(app_env="production"), llm_client=fake)
    assert TestClient(production).post(CHAT, json={"message": "Help"}).status_code == 503


def test_chat_streams_and_keeps_browser_histories_separate() -> None:
    fake = FakeLLMClient([ModelReply(text="Workspace guide", calls=[])] * 3)
    app = create_app(Settings(app_env="test"), llm_client=fake)
    first = TestClient(app)
    second = TestClient(app)
    response = first.post(CHAT, json={"message": "Help with maps"})
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-store"
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "event: final" in response.text and "Workspace guide" in response.text
    final = response.text.split("event: final\ndata: ", maxsplit=1)[1].splitlines()[0]
    assert FinalMessage.model_validate_json(final) == FinalMessage(text="Workspace guide")
    first.post(CHAT, json={"message": "And filters?"})
    second.post(CHAT, json={"message": "New browser"})
    assert [len(messages) for messages in fake.requests] == [1, 3, 1]


def test_chat_rejects_blank_messages_and_unapproved_origins() -> None:
    fake = FakeLLMClient([])
    client = TestClient(create_app(Settings(app_env="test"), llm_client=fake))
    assert client.post(CHAT, json={"message": "  "}).status_code == 422
    response = client.post(
        CHAT, json={"message": "Help"}, headers={"Origin": "https://outside.test"}
    )
    assert response.status_code == 403
    assert not fake.requests


def test_chat_does_not_dispatch_unregistered_calls() -> None:
    fake = FakeLLMClient(
        [
            ModelReply(
                text="Unverified text",
                calls=[
                    FunctionCall(
                        type="function_call", name="asset_query", call_id="call_1", arguments="{}"
                    )
                ],
            )
        ]
    )
    client = TestClient(create_app(Settings(app_env="test"), llm_client=fake))
    response = client.post(CHAT, json={"message": "Count the assets"})
    assert "couldn't determine" in response.text
    assert "Unverified text" not in response.text


def test_timeout_cancels_provider_task() -> None:
    class WaitingProvider:
        cancelled = False

        async def respond(self, messages: list[Message], *, instructions: str) -> ModelReply:
            try:
                await asyncio.sleep(10)
            finally:
                self.cancelled = True
            raise AssertionError("Provider did not cancel")

    provider = WaitingProvider()
    settings = Settings(app_env="test", copilot_timeout_seconds=0.01)
    response = TestClient(create_app(settings, llm_client=provider)).post(
        CHAT, json={"message": "Help"}
    )
    assert "event: error" in response.text and "Copilot timed out" in response.text
    assert provider.cancelled
