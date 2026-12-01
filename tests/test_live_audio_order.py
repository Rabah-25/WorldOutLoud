"""Mock protocol ordering regression; not provider or physical audio evidence."""

import asyncio
import base64
import json
import threading

from backend.repositories.supabase_repository import SupabaseRepository
from backend.services.assistant import live


def test_live_audio_budget_leaves_room_for_complete_speech():
    # Real provider comparison at 128 exhausted reasoning before any output audio.
    assert (
        live.setup("gemini-3.8-live", "en")["setup"]["generationConfig"][
            "maxOutputTokens"
        ]
        == 512
    )


def test_go_away_during_response_drains_audio_before_reconnect(
    client, monkeypatch, gemini_free
):
    gemini_free()
    audio = {
        "modelTurn": {
            "parts": [
                {"inlineData": {"mimeType": "audio/pcm;rate=24000", "data": "AAA="}}
            ]
        }
    }

    class Provider:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def send(self, raw):
            pass

        async def __aiter__(self):
            for event in (
                {"setupComplete": {}},
                {"serverContent": audio},
                {"goAway": {"timeLeft": "10s"}},
                {"serverContent": audio},
                {"serverContent": {"generationComplete": True, "turnComplete": True}},
            ):
                yield json.dumps(event)

    monkeypatch.setattr(live.websockets, "connect", lambda *args, **kwargs: Provider())
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "en"})
        assert socket.receive_json()["ready"]
        assert socket.receive_json() == {"serverContent": audio}
        assert socket.receive_json() == {"serverContent": audio}
        assert socket.receive_json() == {
            "serverContent": {"generationComplete": True, "turnComplete": True}
        }
        assert socket.receive_json() == {"reconnect": True}


def test_audio_is_forwarded_before_slow_history_write(client, monkeypatch, gemini_free):
    gemini_free()
    release = threading.Event()
    finished = threading.Event()
    writes = []

    async def persist(*args, **kwargs):
        writes.append(args)
        await asyncio.to_thread(release.wait, 3)
        finished.set()

    class Provider:
        def __init__(self):
            self.queue = asyncio.Queue()
            self.packets = 0

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        def __aiter__(self):
            return self

        async def __anext__(self):
            return json.dumps(await self.queue.get())

        async def send(self, raw):
            message = json.loads(raw)
            if "setup" in message:
                await self.queue.put({"setupComplete": {}})
            if "audio" in message.get("realtimeInput", {}):
                self.packets += 1
                if self.packets == 2:
                    await self.queue.put(
                        {
                            "serverContent": {
                                "interrupted": True,
                                "modelTurn": {
                                    "parts": [
                                        {
                                            "inlineData": {
                                                "mimeType": "audio/pcm;rate=24000",
                                                "data": "AAA=",
                                            }
                                        }
                                    ]
                                },
                            }
                        }
                    )
                    return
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
                                                b"\x00\x10" * 480
                                            ).decode(),
                                        }
                                    }
                                ]
                            },
                            "turnComplete": True,
                        }
                    }
                )

    monkeypatch.setattr(SupabaseRepository, "question", persist)
    monkeypatch.setattr(live.websockets, "connect", lambda *a, **kw: Provider())
    try:
        with client.websocket_connect("/api/live") as socket:
            socket.send_json({"token": "user-a", "language": "en"})
            assert socket.receive_json()["ready"]
            socket.send_json({"audio": base64.b64encode(b"\x00\x08" * 320).decode()})
            assert socket.receive_json()["serverContent"]["modelTurn"]
            assert not finished.is_set(), "Audio waited for the history write"
            socket.send_json(
                {
                    "audio": base64.b64encode(b"\x00\x08" * 320).decode(),
                    "input_probe": 27,
                }
            )
            assert socket.receive_json() == {"input_probe": 27}
            assert socket.receive_json() == {"serverContent": {"interrupted": True}}
            assert not finished.is_set(), (
                "An interruption waited for the prior history write"
            )
            release.set()
            assert finished.wait(1)
            assert len(writes) == 1
    finally:
        release.set()
