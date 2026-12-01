"""Gemini Live contracts only: no real provider or physical microphone claim."""

import asyncio
import base64
import json
import time

import pytest

from backend.services.assistant import live


def test_retired_processing_route_is_absent_and_only_live_is_exposed(client):
    from conftest import application_routes

    from backend.app import app

    paths = {route.path for route in application_routes(app)}
    assert "/api/speech" not in paths
    assert "local_speech_enabled" not in client.get("/api/config").json()
    assert "/api/live" in paths


@pytest.mark.parametrize("language", ["en", "fr"])
def test_live_microphone_audio_and_generated_audio_followups(
    client, monkeypatch, gemini_free, language
):
    gemini_free()
    sent = []
    closed = []
    input_pcm = base64.b64encode(b"\x00\x08" * 320).decode()
    output_pcm = base64.b64encode(b"\x00\x10" * 480).decode()

    class Provider:
        def __init__(self):
            self.queue = asyncio.Queue()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            closed.append(True)

        def __aiter__(self):
            return self

        async def __anext__(self):
            return json.dumps(await self.queue.get())

        async def send(self, raw):
            data = json.loads(raw)
            sent.append(data)
            if "setup" in data:
                await self.queue.put({"setupComplete": {}})
            if "audio" in data.get("realtimeInput", {}):
                await self.queue.put(
                    {
                        "serverContent": {
                            "modelTurn": {
                                "parts": [
                                    {
                                        "inlineData": {
                                            "mimeType": "audio/pcm;rate=24000",
                                            "data": output_pcm,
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
        socket.send_json({"token": "user-a", "language": language})
        assert socket.receive_json()["ready"]
        for _ in range(2):
            socket.send_json({"audio": input_pcm})
            reply = socket.receive_json()["serverContent"]
            assert reply["modelTurn"]["parts"][0]["inlineData"]["data"] == output_pcm
    assert closed and not live.active
    packets = [
        x["realtimeInput"]["audio"]
        for x in sent
        if "audio" in x.get("realtimeInput", {})
    ]
    assert len(packets) == 2 and all(
        x["mimeType"] == "audio/pcm;rate=16000" and x["data"] == input_pcm
        for x in packets
    )
    assert language in sent[0]["setup"]["systemInstruction"]["parts"][0]["text"]


def test_opt_in_announcement_is_generated_only_in_active_live_session(
    client, monkeypatch, gemini_free
):
    from conftest import USER_A

    from backend.repositories.supabase_repository import Principal
    from backend.runtime.user_state import state_for

    gemini_free()
    sent = []
    state = state_for(Principal(USER_A, "user-a"))
    state.live = object()
    state.last_rtp_received = time.monotonic()
    monkeypatch.setattr(
        state.native,
        "current",
        lambda: {"sequence": 2, "objects": [{"label": "chair", "confidence": 0.9}]},
    )
    event = {
        "label": "chair",
        "text": "Chair detected in the camera view.",
        "language": "en",
        "experimental": True,
    }
    monkeypatch.setattr(state.alerts, "observe", lambda *args: dict(event))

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
            data = json.loads(raw)
            sent.append(data)
            if "setup" in data:
                await self.queue.put({"setupComplete": {}})
            if "clientContent" in data:
                await self.queue.put({"serverContent": {"turnComplete": True}})

    monkeypatch.setattr(live.websockets, "connect", lambda *args, **kwargs: Provider())
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "en"})
        assert socket.receive_json()["ready"]
        result = client.post(
            "/api/alerts",
            headers={"Authorization": "Bearer user-a"},
            json={"enabled": True, "audio": True},
        ).json()["event"]
        assert result["audio_status"] == "QUEUED_GEMINI_LIVE" and "audio" not in result
        assert socket.receive_json()["serverContent"]["turnComplete"]
    assert any("clientContent" in x and event["text"] in json.dumps(x) for x in sent)
    assert not state.voice_active and not state.voice_busy
