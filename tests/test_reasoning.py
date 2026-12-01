import asyncio
import base64

import httpx
import pytest

from backend.repositories.supabase_repository import CloudError
from backend.services.assistant import question as question_service
from backend.services.assistant import reasoning


def test_configured_cloud_still_requires_explicit_turn_consent(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from backend.schemas.assistant import Question

    for key, value in {
        "GEMINI_API_KEY": "contract-key",
        "GEMINI_VISION_MODEL": "contract-model",
        "FREE_TIER_CONFIRMED": "true",
        "ALLOW_CLOUD_IMAGES": "true",
    }.items():
        monkeypatch.setenv(key, value)
    assert not Question(question="Read").allow_cloud_images
    post = AsyncMock()
    result = asyncio.run(
        reasoning.generate(
            SimpleNamespace(post=post),
            "Read",
            "en",
            [{"text": "204", "objects": []}],
            [b"redacted"],
        )
    )
    assert result == (None, "evidence-only", None)
    post.assert_not_awaited()


def test_key_and_enable_flags_do_not_prove_account_eligibility(monkeypatch):
    from backend.services.assistant.gemini_policy import eligibility

    monkeypatch.setenv("GEMINI_API_KEY", "fixture-only")
    monkeypatch.setenv("FREE_TIER_CONFIRMED", "true")
    monkeypatch.setenv("ALLOW_CLOUD_IMAGES", "true")
    assert not reasoning.cloud_configured()
    assert eligibility("vision")["error"] == "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED"


def test_real_image_protocol_timeout_empty_failure_and_cancel(monkeypatch, gemini_free):
    from types import SimpleNamespace

    gemini_free()
    seen = []

    async def handler(request):
        import json

        body = json.loads(request.content)
        seen.append(body)
        assert request.headers["x-goog-api-key"]
        parts = body["contents"][0]["parts"]
        assert base64.b64decode(parts[-1]["inline_data"]["data"]) == b"redacted-fixture"
        assert "gemini-3.5-flash-lite:generateContent" in str(request.url)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": "Une orange est visible."}]}}
                ]
            },
        )

    async def scenario():
        rows = [
            {
                "timestamp": "2026-11-21T12:00:00Z",
                "text": "",
                "objects": [{"label": "orange", "confidence": 0.9}],
            }
        ]
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            assert await reasoning.generate(
                client,
                "Decris cette image",
                "fr",
                rows,
                [b"redacted-fixture"],
                allow_cloud=True,
            ) == ("Une orange est visible.", "gemini", None)
        await reasoning.generation_lock.acquire()
        try:
            assert (
                await reasoning.generate(
                    None, "q", "en", rows, [b"x"], allow_cloud=True
                )
            )[2] == "GEMINI_BUSY"
        finally:
            reasoning.generation_lock.release()

        async def timeout(*args, **kwargs):
            raise httpx.ReadTimeout("private details")

        assert (
            await reasoning.generate(
                SimpleNamespace(post=timeout), "q", "en", rows, [b"x"], allow_cloud=True
            )
        )[2] == "GEMINI_CONNECTION_UNAVAILABLE"

        async def cancelled(*args, **kwargs):
            raise asyncio.CancelledError()

        with pytest.raises(asyncio.CancelledError):
            await reasoning.generate(
                SimpleNamespace(post=cancelled),
                "q",
                "en",
                rows,
                [b"x"],
                allow_cloud=True,
            )
        assert not reasoning.generation_lock.locked()

    asyncio.run(scenario())


def test_known_unconfirmed_object_claim_is_rejected():
    rows = [{"objects": [{"label": "bottle", "confidence": 0.9}]}]
    assert reasoning.grounded("A bottle is visible.", rows)
    assert not reasoning.grounded("A chair is visible.", rows)
    assert not reasoning.grounded("Une chaise est visible.", rows)


def test_gemini_privacy_failure_stops_generation_and_missing_evidence(
    client, cloud, monkeypatch, gemini_free
):
    gemini_free()
    from unittest.mock import AsyncMock

    from conftest import USER_A

    generate = AsyncMock()
    monkeypatch.setattr(reasoning, "generate", generate)
    sid = "44444444-4444-4444-8444-444444444444"
    cloud.sessions[sid] = USER_A
    body = {
        "question": "Describe the last saved image",
        "session_id": sid,
        "allow_cloud_images": True,
    }
    response = client.post(
        "/api/ask", headers={"Authorization": "Bearer user-a"}, json=body
    )
    assert (
        response.status_code == 200 and response.json()["provider"] == "evidence-only"
    )
    generate.assert_not_awaited()
    key = "33333333-3333-4333-8333-333333333333"
    cloud.rows[key] = {
        "id": key,
        "user_id": USER_A,
        "session_id": sid,
        "status": "ready",
        "timestamp": "2026-11-21T12:00:00Z",
        "text": "204",
        "objects": [],
        "image_path": USER_A + "/" + key + ".jpg",
    }
    cloud.images[USER_A + "/" + key + ".jpg"] = b"bad-image"
    monkeypatch.setattr(
        question_service,
        "protected_jpeg",
        lambda _: (_ for _ in ()).throw(ValueError()),
    )
    response = client.post(
        "/api/ask", headers={"Authorization": "Bearer user-a"}, json=body
    )
    assert response.json()["provider_error"] == "PRIVACY_PROCESSING_FAILED"
    generate.assert_not_awaited()


def test_ocr_safety_word_is_evidence_not_a_route_assurance(client, cloud):
    from conftest import USER_A

    sid = "44444444-4444-4444-8444-444444444444"
    key = "33333333-3333-4333-8333-333333333333"
    cloud.sessions[sid] = USER_A
    cloud.rows[key] = {
        "id": key,
        "user_id": USER_A,
        "session_id": sid,
        "status": "ready",
        "timestamp": "2026-11-21T12:00:00Z",
        "text": "SAFE ROOM 204",
        "objects": [],
        "info": "",
    }
    response = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={"question": "Read the sign", "session_id": sid},
    )
    assert (
        response.status_code == 200
        and response.json()["answer"] == "Recognized text: SAFE ROOM 204"
    )
    assert response.json()["provider"] == "evidence-only"


def test_gemini_answer_does_not_fetch_unselected_older_image(
    client, cloud, monkeypatch, gemini_free
):
    gemini_free()
    from unittest.mock import AsyncMock

    import cv2
    import numpy as np
    from conftest import USER_A

    sid = "44444444-4444-4444-8444-444444444444"
    cloud.sessions[sid] = USER_A
    for key, minute in [
        ("33333333-3333-4333-8333-333333333333", "01"),
        ("55555555-5555-4555-8555-555555555555", "00"),
    ]:
        path = USER_A + "/" + key + ".jpg"
        cloud.rows[key] = {
            "id": key,
            "user_id": USER_A,
            "session_id": sid,
            "status": "ready",
            "timestamp": "2026-11-21T12:" + minute + ":00Z",
            "text": "EXIT ROOM 204",
            "objects": [],
            "image_path": path,
        }
        cloud.images[path] = (
            cv2.imencode(".jpg", np.zeros((64, 64, 3), np.uint8))[1].tobytes()
            if minute == "01"
            else b"invalid older image"
        )
    generate = AsyncMock(return_value=("EXIT ROOM 204", "gemini", None))
    monkeypatch.setattr(reasoning, "generate", generate)
    response = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={
            "question": "Read the sign",
            "session_id": sid,
            "allow_cloud_images": True,
        },
    )
    assert response.status_code == 200 and response.json()["provider"] == "gemini"
    assert response.json()["answer"].startswith("Possible reading: ")
    french = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={
            "question": "Lis le panneau",
            "language": "fr",
            "session_id": sid,
            "allow_cloud_images": True,
        },
    )
    assert french.json()["answer"].startswith("Lecture possible : ")
    assert len(generate.await_args.args[4]) == 1
