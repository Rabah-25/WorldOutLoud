import asyncio

import httpx
import pytest

from backend.repositories.supabase_repository import CloudError
from backend.runtime import user_state as runtime
from backend.schemas import assistant as assistant_schemas
from backend.services.assistant import question as question_service
from backend.services.memory import retrieval


def test_semantic_provider_failure_preserves_keyword_search(monkeypatch):
    import backend.app as application

    class Embedding:
        model_id = "model"

        def encode(self, text):
            return [1.0] + [0.0] * 383

    class Repo:
        principal = type("User", (), {"user_id": "test-semantic-user"})()

        async def semantic_search(self, *args):
            raise CloudError("MISSING_RPC")

        async def search(self, *args):
            return [{"text": "SORTIE"}]

    monkeypatch.setattr(runtime, "embedder", Embedding())
    try:
        assert asyncio.run(retrieval.retrieve(Repo(), "exit")) == [{"text": "SORTIE"}]
    finally:
        runtime.states.pop("test-semantic-user", None)


def test_gemini_quota_uses_honest_evidence_fallback(
    client, cloud, monkeypatch, gemini_free
):
    from datetime import datetime, timezone

    from conftest import USER_A

    import backend.app as application

    key = "33333333-3333-4333-8333-333333333333"
    sid = "44444444-4444-4444-8444-444444444444"
    cloud.sessions[sid] = USER_A
    cloud.rows[key] = {
        "id": key,
        "user_id": USER_A,
        "session_id": sid,
        "status": "ready",
        "text": "SORTIE",
        "info": "",
        "objects": [],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "image_path": USER_A + "/" + key + ".jpg",
    }
    import cv2
    import numpy as np

    cloud.images[USER_A + "/" + key + ".jpg"] = cv2.imencode(
        ".jpg", np.zeros((40, 40, 3), np.uint8)
    )[1].tobytes()
    original = cloud.handle

    def transport(request):
        if request.url.host == "generativelanguage.googleapis.com":
            return httpx.Response(429, json={})
        return original(request)

    for name, value in {
        "ALLOW_CLOUD_IMAGES": "true",
        "FREE_TIER_CONFIRMED": "true",
        "GEMINI_API_KEY": "test-key",
        "GEMINI_VISION_MODEL": "test-model",
    }.items():
        monkeypatch.setenv(name, value)
    gemini_free()

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
            monkeypatch.setattr(application.app.state, "http", http)
            from backend.repositories.supabase_repository import (
                Config,
                Principal,
                SupabaseRepository,
            )

            repo = SupabaseRepository(
                Config("https://mock.supabase.co", "public"),
                http,
                Principal(USER_A, "user-a"),
            )
            result = await question_service.answer_question(
                assistant_schemas.Question(
                    question="read",
                    language="fr",
                    scope="memory",
                    session_id=sid,
                    allow_cloud_images=True,
                ),
                repo,
            )
            assert result["answer"] == "Texte reconnu : SORTIE"
            assert (
                result["provider"] == "evidence-only"
                and result["provider_error"] == "GEMINI_RATE_OR_QUOTA"
            )
            assert result["supporting_observations"][0]["id"] == key

    asyncio.run(scenario())


def test_semantic_search_keeps_unembedded_keyword_hits(monkeypatch):
    import backend.app as application

    class Embedding:
        model_id = "model"

        def encode(self, text):
            return [1.0] + [0.0] * 383

    class Repo:
        async def semantic_search(self, *args):
            return [{"id": "vector"}, {"id": "both"}]

        async def search(self, *args):
            return [{"id": "unembedded"}, {"id": "both"}]

    monkeypatch.setattr(runtime, "embedder", Embedding())
    result = asyncio.run(retrieval.retrieve(Repo(), "query", limit=3))
    assert [row["id"] for row in result] == ["unembedded", "both", "vector"]
