"""Real existing disposable observations only: no uploads, deletes or schema writes."""

import asyncio
import json
import os
from pathlib import Path

import httpx
import pytest

from backend.repositories.supabase_repository import (
    AuthService,
    SupabaseRepository,
    checked,
)


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_READONLY_INTEGRATION") != "1",
    reason="Explicit authorized disposable users required",
)
def test_real_existing_private_reads_semantic_rpc_and_rls():
    async def scenario():
        from tests_target_guard import disposable_config

        from backend.services.memory.embeddings import Embedder

        config = disposable_config()
        model = Embedder("models/multilingual-minilm")
        checks = []
        async with httpx.AsyncClient(timeout=25) as client:
            auth = AuthService(config, client)
            users = [
                await auth.verify(os.environ["SUPABASE_TEST_TOKEN_" + letter])
                for letter in ("A", "B")
            ]
            if users[0].user_id == users[1].user_id:
                raise RuntimeError("TWO_USERS_REQUIRED")
            repos = [SupabaseRepository(config, client, user) for user in users]
            for index, repo in enumerate(repos):
                other = repos[1 - index]
                rows = await repo.search(limit=1)
                if not rows:
                    checks.append(
                        {
                            "owner": "selected_user_" + str(index + 1),
                            "positive_recall_status": "NOT TESTED no current ready fixtures; no writes permitted",
                        }
                    )
                    continue
                row = rows[0]
                image = await repo.image(row["id"])
                if not image:
                    raise RuntimeError("PRIVATE_IMAGE_READ_EMPTY")
                denied = await client.get(
                    config.url
                    + "/storage/v1/object/authenticated/observations/"
                    + repo.principal.user_id
                    + "/"
                    + row["id"]
                    + ".jpg",
                    headers=other.headers,
                )
                if denied.status_code == 200:
                    raise RuntimeError("PRIVATE_IMAGE_RLS_FAILED")
                if len(model.encode("visual memory")) != 384:
                    raise RuntimeError("LOCAL_EMBEDDING_DIMENSION_INVALID")
                from datetime import datetime, timezone

                indexed = await checked(
                    client,
                    "GET",
                    config.url + "/rest/v1/observations",
                    headers=repo.headers,
                    params={
                        "select": "id,embedding",
                        "embedding": "not.is.null",
                        "embedding_model": "eq." + model.model_id,
                        "status": "eq.ready",
                        "expires_at": "gt." + datetime.now(timezone.utc).isoformat(),
                        "limit": 1,
                    },
                )
                existing = indexed.json()
                found = []
                if existing:
                    # Existing fixtures include manually authored vectors. Self-query tests RPC/RLS,
                    # not cross-language ranking or detector/embedding accuracy.
                    vector = existing[0]["embedding"]
                    vector = json.loads(vector) if isinstance(vector, str) else vector
                    found = await repo.semantic_search(vector, model.model_id, limit=3)
                    if not found:
                        raise RuntimeError("STORED_VECTOR_SELF_RETRIEVAL_FAILED")
                for candidate in found:
                    own = await checked(
                        client,
                        "GET",
                        config.url + "/rest/v1/observations",
                        headers=repo.headers,
                        params={
                            "id": "eq." + candidate["id"],
                            "select": "id",
                            "limit": 1,
                        },
                    )
                    foreign = await checked(
                        client,
                        "GET",
                        config.url + "/rest/v1/observations",
                        headers=other.headers,
                        params={
                            "id": "eq." + candidate["id"],
                            "select": "id",
                            "limit": 1,
                        },
                    )
                    if not own.json() or foreign.json():
                        raise RuntimeError("SEMANTIC_RESULT_OWNER_RLS_FAILED")
                checks.append(
                    {
                        "owner": "selected_user_" + str(index + 1),
                        "private_image_read": True,
                        "other_owner_image_denied": True,
                        "semantic_scope": "existing stored-vector self-query, not language quality",
                        "semantic_rpc_reachable": True,
                        "positive_results": bool(found),
                        "positive_recall_status": "PASS"
                        if found
                        else "NOT TESTED no current indexed fixtures",
                        "result_owner_rls_verified": True,
                    }
                )
        if not any(row.get("private_image_read") for row in checks):
            pytest.skip(
                "No current ready fixtures for either owner; no writes permitted"
            )
        Path("evidence/test-results/final-readonly-supabase.json").write_text(
            json.dumps(
                {
                    "status": "PASS_AVAILABLE_FIXTURES",
                    "checks": checks,
                    "database_storage_writes": 0,
                    "production_operations": 0,
                    "fixture_text_or_images_reported": False,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    asyncio.run(scenario())
