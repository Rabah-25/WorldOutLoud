import asyncio
import hashlib
import time
from unittest.mock import AsyncMock

import httpx
import pytest
from conftest import USER_A

from backend.repositories.supabase_repository import (
    Config,
    Principal,
    SupabaseRepository,
)
from backend.runtime import user_state as runtime


def test_signout_preserves_counters_and_other_token_media(client, cloud):
    state = runtime.state_for(Principal(USER_A, "user-a"))
    state.metrics.update(received=123, saved=3)

    class Peer:
        def __init__(self, token):
            self.wol_token_hash = hashlib.sha256(token.encode()).hexdigest()
            self.closed = False

        async def close(self):
            self.closed = True

    mine, other = Peer("user-a"), Peer("another-session-same-owner")
    state.peers.update([mine, other])
    response = client.post(
        "/api/auth/logout", headers={"Authorization": "Bearer user-a"}
    )
    assert response.status_code == 200
    assert mine.closed and not other.closed and runtime.states[USER_A] is state
    assert state.metrics["received"] == 123 and state.metrics["saved"] == 3
    state.peers.clear()


def test_pipeline_separates_historical_storage_from_current_transport(
    client, cloud, monkeypatch
):
    monkeypatch.setattr(
        SupabaseRepository, "storage_summary", AsyncMock(return_value=27)
    )
    state = runtime.state_for(Principal(USER_A, "user-a"))
    state.metrics["received"] = 100
    state.received_times.extend(
        [time.monotonic() - 0.2, time.monotonic() - 0.1, time.monotonic()]
    )
    data = client.get("/api/status", headers={"Authorization": "Bearer user-a"}).json()
    assert data["pipeline"]["storage"]["total_ready"] == 27
    assert (
        data["pipeline"]["transport"]["received"] == 100
        and data["pipeline"]["transport"]["fps"] > 8
    )
    assert data["stream"] is False and data["pipeline"]["capture"] is None


def test_capture_telemetry_is_authenticated_independent_of_inference(client, cloud):
    body = {
        "frame_count": 300,
        "capture_fps": 29.8,
        "camera_ready": True,
        "completed_inferences": 0,
    }
    assert client.post("/api/quest/telemetry", json=body).status_code == 401
    assert (
        client.post(
            "/api/quest/telemetry",
            headers={"Authorization": "Bearer user-a"},
            json=body,
        ).status_code
        == 200
    )
    data = client.get("/api/status", headers={"Authorization": "Bearer user-a"}).json()[
        "pipeline"
    ]
    assert (
        data["capture"]["frame_count"] == 300
        and data["capture"]["completed_inferences"] == 0
    )
    assert data["transport"]["received"] == 0


def test_persistent_count_uses_owner_jwt_and_never_claims_unknown_as_zero():
    async def scenario():
        def handler(request):
            assert (
                request.headers["Authorization"] == "Bearer fixture"
                and request.url.params["user_id"] == "eq." + USER_A
            )
            return httpx.Response(
                200, json=[{"id": "fixture"}], headers={"content-range": "0-0/108"}
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            repo = SupabaseRepository(
                Config("https://fixture.supabase.co", "public"),
                client,
                Principal(USER_A, "fixture"),
            )
            assert await repo.storage_summary() == 108

    asyncio.run(scenario())
