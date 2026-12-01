import asyncio
import hashlib
import json
import os
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from backend.repositories.supabase_repository import CloudError
from backend.services.assistant import gemini_policy as policy
from backend.services.assistant import reasoning


def test_unverified_account_cannot_send_any_provider_request(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unit-private")
    monkeypatch.setenv("FREE_TIER_CONFIRMED", "true")
    monkeypatch.setenv("ALLOW_CLOUD_IMAGES", "true")
    post = AsyncMock()
    result = asyncio.run(
        reasoning.generate(
            SimpleNamespace(post=post),
            "Read",
            "en",
            [{"text": "204"}],
            [b"image"],
            allow_cloud=True,
        )
    )
    assert result[2] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"
    post.assert_not_awaited()


@pytest.mark.parametrize(
    "change",
    [
        {"billing_attached": True},
        {"tier": "Paid"},
        {"key_sha256": "other"},
        {"checked_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()},
    ],
)
def test_paid_stale_or_wrong_account_proof_fails_closed(gemini_free, change):
    path = gemini_free()
    data = json.loads(path.read_text())
    data.update(change)
    path.write_text(json.dumps(data))
    assert (
        policy.eligibility("vision")["error"] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"
    )
    with pytest.raises(CloudError):
        policy.reserve("vision", 10)


def test_quota_count_persists_and_reset_recovers_without_retry_storm(
    gemini_free, monkeypatch
):
    gemini_free()
    policy.reserve("vision", 100)
    path = __import__("pathlib").Path(os.environ["GEMINI_USAGE_FILE"])
    data = json.loads(path.read_text())
    assert next(iter(data.values()))["requests"] == 1
    policy.quota("vision", "0.01")
    with pytest.raises(CloudError, match="GEMINI_RATE_OR_QUOTA"):
        policy.reserve("vision", 1)
    data = json.loads(path.read_text())
    entry = next(iter(data.values()))
    entry["blocked_until"] = time.time() - 1
    path.write_text(json.dumps(data))
    policy.reserve("vision", 100)
    assert next(iter(json.loads(path.read_text()).values()))["requests"] == 2


def test_live_429_without_retry_after_does_not_invent_a_daily_lockout(gemini_free):
    gemini_free()
    policy.reserve("live", 100)
    before = time.time()
    policy.quota("live")
    status = policy.eligibility("live")
    assert 59 <= status["blocked_until"] - before <= 61
    assert 1 <= policy.retry_after("live") <= 60
    with pytest.raises(CloudError, match="GEMINI_RATE_OR_QUOTA"):
        policy.reserve("live", 100)


def test_health_does_not_claim_key_or_eligibility_as_provider_success(
    client, gemini_free
):
    gemini_free()
    status = client.get("/api/config").json()
    assert (
        status["gemini_vision"]["model"] == policy.VISION_MODEL
        and status["gemini_live"]["model"] == policy.LIVE_MODEL
    )
    assert (
        status["gemini_vision"]["status"] == "ELIGIBLE_NOT_TESTED"
        and not status["gemini_vision"]["available"]
    )
    assert os.environ["GEMINI_API_KEY"] not in json.dumps(status)


def test_duplicate_generation_is_owner_scoped_and_no_image_reupload(gemini_free):
    gemini_free()
    post = AsyncMock(
        return_value=httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": "EXIT204"}]}}]}
        )
    )

    async def scenario():
        args = (
            SimpleNamespace(post=post),
            "Read",
            "en",
            [{"text": "EXIT204"}],
            [b"image"],
        )
        for owner in ("a", "a", "b"):
            assert (await reasoning.generate(*args, allow_cloud=True, owner=owner))[
                1
            ] == "gemini"

    asyncio.run(scenario())
    assert post.await_count == 2


def test_429_single_attempt_and_clear_evidence_fallback(gemini_free):
    gemini_free()
    post = AsyncMock(return_value=httpx.Response(429, headers={"Retry-After": "60"}))

    async def scenario():
        args = (
            SimpleNamespace(post=post),
            "Read",
            "fr",
            [{"text": "SORTIE"}],
            [b"image"],
        )
        for _ in range(2):
            assert (await reasoning.generate(*args, allow_cloud=True))[
                2
            ] == "GEMINI_RATE_OR_QUOTA"

    asyncio.run(scenario())
    assert post.await_count == 1


def test_live_ineligible_never_opens_provider_socket(client, monkeypatch):
    monkeypatch.setenv("ALLOW_GEMINI_LIVE", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "unit-private")
    connect = __import__("unittest.mock", fromlist=["Mock"]).Mock()
    monkeypatch.setattr("backend.services.assistant.live.websockets.connect", connect)
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "en"})
        assert socket.receive_json()["error"] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"
    connect.assert_not_called()


@pytest.mark.parametrize("consent", [False, True])
def test_live_images_are_on_demand_consent_scoped_and_resources_close(
    client, gemini_free, monkeypatch, consent
):
    from backend.services.assistant import live

    gemini_free()
    sent = []
    closed = []
    image = __import__("unittest.mock", fromlist=["Mock"]).Mock(
        return_value=(b"redacted-contract-image", "2026-11-22T10:00:00Z")
    )
    monkeypatch.setattr(live, "current_image", image)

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
            event = json.loads(raw)
            sent.append(event)
            if "setup" in event:
                await self.queue.put({"setupComplete": {}})
                await self.queue.put(
                    {
                        "toolCall": {
                            "functionCalls": [
                                {
                                    "id": "visual",
                                    "name": "get_current_context",
                                    "args": {},
                                }
                            ]
                        }
                    }
                )
            if "toolResponse" in event:
                await self.queue.put({"serverContent": {"turnComplete": True}})

    monkeypatch.setattr(live.websockets, "connect", lambda *args, **kwargs: Provider())
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "fr", "allow_images": consent})
        assert socket.receive_json()["ready"]
        assert socket.receive_json()["serverContent"]["turnComplete"]
    assert bool(image.call_count) == consent
    assert not any("video" in message.get("realtimeInput", {}) for message in sent)
    response = next(
        message["toolResponse"]["functionResponses"][0]
        for message in sent
        if "toolResponse" in message
    )
    assert response["id"] == "visual"
    assert bool(response.get("parts")) is consent
    if consent:
        assert response["response"]["camera_image"] == {"$ref": "current.jpg"}
        image = response["parts"][0]["inlineData"]
        assert (
            image["mimeType"] == "image/jpeg" and image["displayName"] == "current.jpg"
        )
        assert (
            __import__("base64").b64decode(image["data"]) == b"redacted-contract-image"
        )
    else:
        assert response["response"]["image_status"] == "consent_required"
        assert "camera_image" not in response["response"]
    assert closed and not live.active


def test_live_history_tool_applies_time_and_owner_scope(
    client, cloud, gemini_free, monkeypatch
):
    from conftest import USER_A

    from backend.repositories.supabase_repository import SupabaseRepository
    from backend.services.assistant import live

    gemini_free()
    calls = []

    async def evidence(repo, sid, since, until, query, limit):
        calls.append((repo.principal.user_id, sid, since, until, query))
        return []

    monkeypatch.setattr(SupabaseRepository, "session_evidence", evidence)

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
                await self.queue.put(
                    {
                        "toolCall": {
                            "functionCalls": [
                                {
                                    "id": "memory",
                                    "name": "search_memory",
                                    "args": {"query": "il y a cinq minutes"},
                                }
                            ]
                        }
                    }
                )
            if "toolResponse" in event:
                await self.queue.put({"serverContent": {"turnComplete": True}})

    monkeypatch.setattr(live.websockets, "connect", lambda *args, **kwargs: Provider())
    sid = "44444444-4444-4444-8444-444444444444"
    with client.websocket_connect("/api/live") as socket:
        socket.send_json({"token": "user-a", "language": "fr", "session_id": sid})
        assert socket.receive_json()["ready"]
        assert socket.receive_json()["serverContent"]["turnComplete"]
    assert (
        calls[0][0] == USER_A
        and calls[0][1] == sid
        and calls[0][2]
        and calls[0][3]
        and not calls[0][4]
    )


@pytest.mark.parametrize(
    "dimension,value",
    [("rpm", "unlimited"), ("rpd", None), ("concurrent_sessions", None)],
)
def test_explicit_unlimited_or_unspecified_live_dimensions(
    gemini_free, dimension, value
):
    path = gemini_free()
    data = json.loads(path.read_text())
    limits = data["models"][policy.LIVE_MODEL]
    limits.update(rpm="unlimited", rpd=None, tpm=65000, concurrent_sessions=None)
    limits[dimension] = value
    path.write_text(json.dumps(data))
    assert policy.eligibility("live")["error"] is None
    for _ in range(3):
        policy.reserve("live", 16000)
    with pytest.raises(CloudError, match="GEMINI_LOCAL_QUOTA_GUARD"):
        policy.reserve("live", 18000)


@pytest.mark.parametrize(
    "change", [{"key_project_verified": False}, {"project_id": "different-project"}]
)
def test_unmatched_project_binding_never_authorizes_generation(gemini_free, change):
    path = gemini_free()
    data = json.loads(path.read_text())
    data.update(change)
    path.write_text(json.dumps(data))
    assert policy.eligibility("live")["error"] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"


@pytest.mark.parametrize("value", [0, -1, True, "unknown", 1.5])
def test_malformed_live_quota_dimensions_fail_closed(gemini_free, value):
    path = gemini_free()
    data = json.loads(path.read_text())
    data["models"][policy.LIVE_MODEL]["rpd"] = value
    path.write_text(json.dumps(data))
    assert policy.eligibility("live")["error"] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"


def test_missing_dimension_is_not_silently_unlimited(gemini_free):
    path = gemini_free()
    data = json.loads(path.read_text())
    del data["models"][policy.LIVE_MODEL]["rpd"]
    path.write_text(json.dumps(data))
    assert policy.eligibility("live")["error"] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"


def test_38_live_preserves_synchronous_privacy_tool_flow():
    from backend.services.assistant.live import setup

    config = setup(policy.LIVE_MODEL, "fr")["setup"]
    assert config["model"] == "models/gemini-3.8-live"
    assert all(
        tool["behavior"] == "BLOCKING"
        for tool in config["tools"][0]["functionDeclarations"]
    )
    assert "thinkingConfig" not in config["generationConfig"]
