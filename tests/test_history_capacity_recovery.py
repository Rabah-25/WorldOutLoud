"""Persistence quota simulations; production limits and existing data are never changed."""

import asyncio
import base64
import json
from unittest.mock import AsyncMock

import pytest

from backend.repositories.supabase_repository import CloudError, SupabaseRepository
from backend.services.assistant import live


@pytest.mark.parametrize(
    "code,status,expected",
    [
        ("SUPABASE_QUOTA", 429, 200),
        ("SUPABASE_CONNECTION_FAILED", 503, 200),
        ("SUPABASE_ACCESS_DENIED", 403, 403),
    ],
)
def test_answer_survives_history_capacity_failure_but_never_access_denial(
    client, monkeypatch, code, status, expected
):
    monkeypatch.setattr(
        SupabaseRepository, "question", AsyncMock(side_effect=CloudError(code, status))
    )
    response = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={"question": "What can you see?", "scope": "current", "language": "en"},
    )
    assert response.status_code == expected
    if expected == 200:
        result = response.json()
        assert (
            result["answer"]
            and not result["history_saved"]
            and result["history_error"] == code
        )


def test_history_quota_does_not_interrupt_live_audio_or_followup(
    client, monkeypatch, gemini_free
):
    gemini_free()
    monkeypatch.setattr(
        SupabaseRepository,
        "question",
        AsyncMock(side_effect=CloudError("SUPABASE_QUOTA", 429)),
    )

    class Provider:
        def __init__(self):
            self.queue = asyncio.Queue()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        def __aiter__(self):
            return self

        async def __anext__(self):
            return json.dumps(await self.queue.get())

        async def send(self, raw):
            event = json.loads(raw)
            if "setup" in event:
                await self.queue.put({"setupComplete": {}})
            if "audio" in event.get("realtimeInput", {}):
                await self.queue.put(
                    {
                        "serverContent": {
                            "inputTranscription": {"text": "Hello"},
                            "outputTranscription": {"text": "Bonjour"},
                            "modelTurn": {
                                "parts": [
                                    {
                                        "inlineData": {
                                            "mimeType": "audio/pcm;rate=24000",
                                            "data": base64.b64encode(
                                                b"\0\1" * 480
                                            ).decode(),
                                        }
                                    }
                                ]
                            },
                            "turnComplete": True,
                        }
                    }
                )

    monkeypatch.setattr(live.websockets, "connect", lambda *args, **kwargs: Provider())
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "en"})
        assert socket.receive_json()["ready"]
        for _ in range(2):
            socket.send_json({"audio": base64.b64encode(b"\0\1" * 320).decode()})
            assert socket.receive_json()["serverContent"]["modelTurn"]
            warning = socket.receive_json()
            assert (
                warning["history_error"] == "SUPABASE_QUOTA"
                and not warning["history_saved"]
            )
