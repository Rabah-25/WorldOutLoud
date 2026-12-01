import asyncio
import base64
import json
import os
import time
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import app
from backend.schemas.quest import NativeBatch
from backend.services.assistant.live import audio_input, setup
from backend.services.quest.context import NativeContext


def batch(**changes):
    return dict(
        sequence=1,
        camera_timestamp=datetime.now(timezone.utc).isoformat(),
        age_ms=80,
        inference_ms=80,
        eye="left",
        objects=[
            dict(
                label="chair",
                confidence=0.8,
                box=[0.1, 0.2, 0.4, 0.6],
                distance_m=1.2,
                distance_status="approximate_current_depth",
            )
        ],
        **changes,
    )


def test_native_validation_and_expiry(monkeypatch):
    context = NativeContext()
    context.update(NativeBatch(**batch()))
    assert context.current()["objects"][0]["distance_m"] == 1.2
    context.received -= 1
    assert context.current() is None
    bad = batch()
    bad["age_ms"] = 400
    with pytest.raises(ValidationError):
        NativeBatch(**bad)
    bad = batch()
    bad["objects"][0]["box"] = [0.5, 0.2, 0.1, 0.6]
    with pytest.raises(ValidationError):
        NativeBatch(**bad)
    bad = batch()
    bad["objects"][0]["distance_status"] = "invalid_or_unaligned"
    with pytest.raises(ValidationError):
        NativeBatch(**bad)


def test_live_protocol_audio_and_language():
    raw = base64.b64encode(b"\x00\x00" * 320).decode()
    assert (
        audio_input({"audio": raw})["realtimeInput"]["audio"]["mimeType"]
        == "audio/pcm;rate=16000"
    )
    with pytest.raises(ValueError):
        audio_input({"audio": "%%%bad"})
    with pytest.raises(ValueError):
        audio_input({"audio": base64.b64encode(b"x").decode()})
    config = setup("configured-model", "fr", "resume-handle")["setup"]
    assert config["model"] == "models/configured-model"
    assert config["sessionResumption"]["handle"] == "resume-handle"
    assert "fr" in config["systemInstruction"]["parts"][0]["text"]


@pytest.mark.parametrize(
    "reason",
    [
        "camera_moved_since_capture",
        "depth_not_ready",
        "depth_unsupported",
        "depth_center_unavailable",
        "depth_discontinuous",
        "depth_outside_range",
        "depth_low_confidence",
        "depth_outside_frustum",
        "depth_occluded",
        "depth_no_hit",
        "depth_reprojection_inconsistent",
    ],
)
def test_depth_unavailable_reasons_never_claim_a_numeric_distance(reason):
    data = batch()
    data["objects"][0].update(distance_m=None, distance_status=reason)
    assert NativeBatch(**data).objects[0].distance_m is None
    data["objects"][0]["distance_m"] = 1.2
    with pytest.raises(ValidationError):
        NativeBatch(**data)


def test_native_provenance_and_surface_confidence_are_not_gemini_interpretations():
    data = batch()
    data["objects"][0].update(
        source="quest_yolov9t",
        depth_normal_confidence=0.8,
        depth_association="current_view_reprojection_verified",
    )
    assert NativeBatch(**data).objects[0].source == "quest_yolov9t"
    data["objects"][0]["depth_normal_confidence"] = 0.2
    with pytest.raises(ValidationError):
        NativeBatch(**data)
    data["objects"][0].update(source="gemini", depth_normal_confidence=0.8)
    with pytest.raises(ValidationError):
        NativeBatch(**data)


def test_live_disabled_without_cloud_access(monkeypatch, client):
    monkeypatch.delenv("ALLOW_GEMINI_LIVE", raising=False)
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "en"})
        assert socket.receive_json()["error"] == "LIVE_DISABLED"
    headers = {"Authorization": "Bearer user-a"}
    assert (
        client.post(
            "/api/quest/observations", json=batch(), headers=headers
        ).status_code
        == 200
    )
    assert client.get("/api/quest/observations").status_code == 401
    assert (
        client.get(
            "/api/quest/observations", headers={"Authorization": "Bearer user-b"}
        ).json()["observation"]
        is None
    )


def test_mock_provider_handshake_interruption_memory_and_key_isolation(
    monkeypatch, client, gemini_free
):
    """Protocol simulation only; does not establish actual Gemini compatibility."""
    sent = []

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
            sent.append(event)
            if "setup" in event:
                await self.queue.put({"setupComplete": {}})
            if "audio" in event.get("realtimeInput", {}):
                await self.queue.put(
                    {
                        "sessionResumptionUpdate": {
                            "newHandle": "provider-private-handle"
                        }
                    }
                )
                await self.queue.put(
                    {
                        "toolCall": {
                            "functionCalls": [
                                {
                                    "id": "call-1",
                                    "name": "search_memory",
                                    "args": {"query": "door"},
                                }
                            ]
                        }
                    }
                )
            if "toolResponse" in event:
                await self.queue.put(
                    {"serverContent": {"interrupted": True, "turnComplete": True}}
                )

    for name, value in {
        "ALLOW_GEMINI_LIVE": "true",
        "FREE_TIER_CONFIRMED": "true",
        "GEMINI_LIVE_MODEL": "test-model",
        "GEMINI_API_KEY": "never-leak-provider-key",
    }.items():
        monkeypatch.setenv(name, value)
    gemini_free()
    monkeypatch.setattr(
        "backend.services.assistant.live.websockets.connect", lambda *a, **k: Provider()
    )
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "fr"})
        ready = socket.receive_json()
        assert ready["ready"] and "resume_id" in ready
        socket.send_json({"audio": base64.b64encode(b"\x00\x00" * 320).decode()})
        response = socket.receive_json()
        assert response["serverContent"]["interrupted"] is True
        assert "provider-private-handle" not in json.dumps(response)
        assert "never-leak-provider-key" not in json.dumps(response)
        voice = client.get(
            "/api/status", headers={"Authorization": "Bearer user-a"}
        ).json()["pipeline"]["voice"]
        assert voice["interrupted_events"] == 1 and voice["turn_complete_events"] == 1
        assert (
            voice["generation_complete_events"] == 0
            and voice["last_turn_output_samples"] == 0
        )
    assert any("toolResponse" in event for event in sent)


def test_surface_ahead_without_yolo_detections():
    from datetime import datetime, timedelta, timezone

    import pytest
    from pydantic import ValidationError

    from backend.schemas.quest import NativeBatch

    now = datetime.now(timezone.utc)
    payload = dict(
        sequence=1,
        camera_timestamp=now,
        age_ms=20,
        inference_ms=15,
        eye="left",
        objects=[],
    )
    surface = dict(
        distance_m=1.25,
        distance_status="approximate_current_depth",
        source="meta_environment_raycast",
        measured_at=now,
        camera_timestamp=now,
        valid_samples=5,
    )
    assert (
        NativeBatch(**payload, surface_ahead=surface).surface_ahead.distance_m == 1.25
    )
    for invalid in (
        dict(valid_samples=2),
        dict(camera_timestamp=now - timedelta(seconds=0.3)),
        dict(distance_status="depth_no_hit"),
    ):
        with pytest.raises(ValidationError):
            NativeBatch(**payload, surface_ahead=surface | invalid)
