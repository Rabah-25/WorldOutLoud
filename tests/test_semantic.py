import asyncio

import httpx
import pytest

from backend.repositories.supabase_repository import (
    Config,
    Principal,
    SupabaseRepository,
)


def test_semantic_contract_uses_user_jwt_and_metadata_filters():
    requests = []

    def handle(request):
        import json

        payload = json.loads(request.content)
        requests.append(payload)
        assert request.headers["authorization"] == "Bearer user-a"
        assert request.headers["apikey"] == "public"
        return httpx.Response(200, json=[])

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            repo = SupabaseRepository(
                Config("https://mock.supabase.co", "public"),
                client,
                Principal("owner", "user-a"),
            )
            await repo.embed_observation("id", [1.0] + [0.0] * 383, "model")
            await repo.semantic_search(
                [1.0] + [0.0] * 383,
                "model",
                "sortie",
                since="2026-01-01T00:00:00Z",
                label="chair",
                limit=3,
            )

    asyncio.run(scenario())
    assert len(requests[1]["p_embedding"]) == 384
    assert requests[1]["p_query"] == "sortie" and requests[1]["p_label"] == "chair"
    assert (
        requests[1]["p_since"] == "2026-01-01T00:00:00Z" and requests[1]["p_limit"] == 3
    )
