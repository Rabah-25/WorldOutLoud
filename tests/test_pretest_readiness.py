import asyncio
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest.mock import Mock

import httpx
import pytest

from backend.api.routes import assistant as assistant_routes
from backend.runtime import user_state as runtime
from backend.schemas import assistant as assistant_schemas
from backend.services.assistant import question as question_service


def test_recent_archive_is_memory_not_current_when_camera_stops(client, cloud):
    from conftest import USER_A

    key = "33333333-3333-4333-8333-333333333333"
    sid = "44444444-4444-4444-8444-444444444444"
    cloud.sessions[sid] = USER_A
    cloud.rows[key] = {
        "id": key,
        "user_id": USER_A,
        "session_id": sid,
        "status": "ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "text": "RECENT ARCHIVE",
        "objects": [],
    }
    current = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={"question": "Read the sign", "scope": "current"},
    ).json()
    assert current["evidence"] == [] and "RECENT ARCHIVE" not in current["answer"]
    memory = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={"question": "What did the sign say?", "session_id": sid},
    ).json()
    assert "RECENT ARCHIVE" in memory["answer"]


def test_capacity_probe_cannot_reach_production_and_never_mutates_data():
    from scripts.preflight import capacity

    private = {
        "DISPOSABLE_AUTHORIZED": "true",
        "SUPABASE_TEST_PROJECT_REF": "disposable",
        "SUPABASE_URL": "https://disposable.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "public",
        "SUPABASE_SECRET_KEY": "sb_secret_fixture",
        "SUPABASE_TEST_EMAIL_B": "fixture@example.test",
        "SUPABASE_TEST_PASSWORD_B": "fixture",
    }
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.path.endswith("/token"):
            return httpx.Response(
                200,
                json={"access_token": "fixture-token", "user": {"id": "fixture-owner"}},
            )
        if request.url.path.endswith("/logout"):
            assert request.url.params["scope"] == "local"
            return httpx.Response(204)
        assert (
            request.method == "GET" and request.headers["apikey"] == "sb_secret_fixture"
        )
        assert (
            "Authorization" not in request.headers
            and request.url.params["user_id"] == "eq.fixture-owner"
        )
        return httpx.Response(200, json=[], headers={"Content-Range": "0-0/30"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(RuntimeError):
            capacity(private, {"SUPABASE_URL": private["SUPABASE_URL"]}, client=client)
        assert not seen
        result = capacity(
            private, {"SUPABASE_URL": "https://production.supabase.co"}, client=client
        )
        assert result["ok"] and result["capacity"]["observations"]["remaining"] == 170
        assert all(
            r.method == "GET" or r.url.path.startswith("/auth/v1/") for r in seen
        )


def test_demo_preserves_public_stun_but_never_inherits_production_turn_credentials():
    from fastapi import HTTPException

    from scripts.check_config import demo_ice

    production = {
        "WEBRTC_STUN_URL": "stun:fixture.test:3478",
        "WEBRTC_TURN_URL": "turn:production.test:3478",
        "WEBRTC_TURN_FREE_CONFIRMED": "true",
        "WEBRTC_TURN_CREDENTIAL": "private-production-fixture",
    }
    result = demo_ice({}, production)
    assert (
        result["WEBRTC_STUN_URL"] == production["WEBRTC_STUN_URL"]
        and result["WEBRTC_TURN_CREDENTIAL"] == ""
        and result["WEBRTC_TURN_URL"] == ""
    )
    with pytest.raises(HTTPException):
        demo_ice({"WEBRTC_TURN_URL": "turn:fixture.test:3478"}, production)
    assert demo_ice({"WEBRTC_STUN_URL": ""}, production)["WEBRTC_STUN_URL"] == ""


def test_interrupt_unwinds_owned_backend_without_touching_other_processes(
    monkeypatch, tmp_path
):
    from types import SimpleNamespace

    from scripts import check_config, start_demo

    stopped = []
    child = SimpleNamespace(
        poll=lambda: None,
        terminate=lambda: stopped.append("owned backend"),
        wait=lambda timeout: 0,
    )
    private = {
        "DISPOSABLE_AUTHORIZED": "true",
        "SUPABASE_TEST_PROJECT_REF": "fixture",
        "SUPABASE_URL": "https://fixture.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "public",
    }
    monkeypatch.setattr(check_config, "check", lambda *args: [])
    monkeypatch.setattr(
        start_demo,
        "dotenv_values",
        lambda p: (
            private
            if p.name == ".env.disposable"
            else {"SUPABASE_URL": "https://production.supabase.co"}
        ),
    )
    monkeypatch.setattr(check_config, "demo_gemini", lambda root: {})
    monkeypatch.setattr(start_demo.subprocess, "Popen", lambda *args, **kwargs: child)

    def interrupt(*args, **kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr(start_demo.httpx, "get", interrupt)
    monkeypatch.setattr("sys.argv", ["start_demo", str(tmp_path)])
    start_demo.main()
    assert stopped == ["owned backend"]


def test_frame_that_stales_while_waiting_for_inference_is_not_used(client, monkeypatch):
    import time
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import numpy as np
    from conftest import USER_A

    from backend.repositories.supabase_repository import Principal

    async def scenario():
        lock = asyncio.Lock()
        monkeypatch.setattr(runtime, "inference_lock", lock)
        state = runtime.state_for(Principal(USER_A, "user-a"))
        state.live = object()
        state.latest_frame = np.zeros((64, 64, 3), np.uint8)
        state.latest_received = time.monotonic()
        state.latest_timestamp = datetime.now(timezone.utc).isoformat()
        describe = Mock()
        monkeypatch.setattr(state.vision, "describe", describe)
        repo = SimpleNamespace(
            principal=Principal(USER_A, "user-a"), question=AsyncMock()
        )
        await lock.acquire()
        task = asyncio.create_task(
            question_service.answer_question(
                assistant_schemas.Question(question="Read the sign", scope="current"),
                repo,
            )
        )
        await asyncio.sleep(0.02)
        state.latest_received -= 3
        lock.release()
        response = await task
        assert (
            response["evidence"] == [] and response["current_frame_timestamp"] is None
        )
        describe.assert_not_called()

    asyncio.run(scenario())


def test_typed_question_suppresses_alerts_and_cancellation_clears_busy(
    client, monkeypatch
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from conftest import USER_A

    import backend.services.assistant.turns as turns
    from backend.repositories.supabase_repository import Principal

    state = runtime.state_for(Principal(USER_A, "user-a"))
    state.live = object()
    state.last_rtp_received = __import__("time").monotonic()
    monkeypatch.setattr(state.native, "current", lambda: {"sequence": 2, "objects": []})
    observe = Mock(return_value=None)
    monkeypatch.setattr(state.alerts, "observe", observe)

    async def interrupted(request, work, timeout):
        try:
            assert state.active_questions == 1
            await assistant_routes.proactive_alert(
                assistant_schemas.AlertRequest(enabled=True), repo
            )
            assert observe.call_args.args[-1] is True
            raise asyncio.CancelledError()
        finally:
            work.close()

    repo = SimpleNamespace(principal=Principal(USER_A, "user-a"))
    monkeypatch.setattr(turns, "connected_turn", interrupted)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(
            assistant_routes.ask(
                assistant_schemas.Question(question="Read the sign"), None, repo
            )
        )
    assert state.active_questions == 0
