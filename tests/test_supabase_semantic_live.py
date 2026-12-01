"""REAL disposable-project vector/RLS experiments. Never uses the production target."""

import asyncio
import json
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cv2
import httpx
import numpy as np
import pytest

from backend.repositories.supabase_repository import (
    AuthService,
    CloudError,
    Config,
    SupabaseRepository,
)
from backend.runtime import user_state as runtime
from backend.services.memory import retrieval
from backend.services.memory.embeddings import Embedder


def disposable_config():
    ref = os.environ["SUPABASE_TEST_PROJECT_REF"]
    production = Path("supabase/.temp/project-ref").read_text().strip()
    if os.getenv("DISPOSABLE_AUTHORIZED") != "true" or ref == production:
        raise RuntimeError("Explicit separate disposable project required")
    config = Config.environment()
    if config.url != "https://" + ref + ".supabase.co":
        raise RuntimeError("Disposable target mismatch")
    return config


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_SEMANTIC_INTEGRATION") != "1",
    reason="Separate authorized Free project and two real user tokens required",
)
def test_real_vector_lifecycle_filters_and_two_user_isolation():
    async def scenario():
        config = disposable_config()
        model = Embedder("models/multilingual-minilm")
        checks = []
        timings = {}
        run = secrets.token_hex(5)
        cutoff = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat()

        def passed(name):
            checks.append(name)

        async with httpx.AsyncClient(timeout=25) as client:
            auth = AuthService(config, client)
            a = await auth.verify(os.environ["SUPABASE_TEST_TOKEN_A"])
            b = await auth.verify(os.environ["SUPABASE_TEST_TOKEN_B"])
            if a.user_id == b.user_id:
                raise AssertionError("Two distinct real users required")
            owner = SupabaseRepository(config, client, a)
            other = SupabaseRepository(config, client, b)
            sa = await owner.start_session("web", "Semantic disposable " + run)
            sb = await other.start_session("web", "Semantic disposable " + run)
            passed("two_real_authenticated_users")
            with pytest.raises(CloudError):
                await auth.verify("invalid-jwt", force=True)
            passed("invalid_jwt_rejected")
            created = []

            async def save(repo, session, text, label="", vector=True, old=False):
                image = np.random.default_rng().integers(0, 255, (96, 128, 3), np.uint8)
                jpeg = cv2.imencode(".jpg", image)[1].tobytes()
                timestamp = (
                    datetime.now(timezone.utc) - timedelta(seconds=60 if old else 0)
                ).isoformat()
                objects = (
                    [
                        {
                            "label": label,
                            "confidence": 0.9,
                            "box": [0, 0, 10, 10],
                            "distance_m": None,
                        }
                    ]
                    if label
                    else []
                )
                result = await repo.save(
                    jpeg,
                    text,
                    objects,
                    100,
                    session,
                    {"fixture": "authored semantic DB test; not detector output"},
                    captured_at=timestamp,
                )
                if not result["saved"]:
                    raise AssertionError("Unique test fixture must be saved")
                created.append((repo, result["id"]))
                if vector:
                    value = model.encode(text)
                    if len(value) != 384 or abs(np.linalg.norm(value) - 1) > 1e-5:
                        raise AssertionError("Model vector contract failed")
                    start = time.perf_counter()
                    await repo.embed_observation(result["id"], value, model.model_id)
                    timings.setdefault("vector_write_ms", []).append(
                        round((time.perf_counter() - start) * 1000, 2)
                    )
                return result["id"], jpeg

            try:
                exit_id, jpeg = await save(
                    owner,
                    sa,
                    "The emergency exit is beside the reception desk. " + run,
                    "exit",
                    old=True,
                )
                duplicate = await owner.save(
                    jpeg, "must not overwrite existing fixture", [], 100, sa
                )
                if not duplicate["duplicate"] or duplicate["id"] != exit_id:
                    raise AssertionError("Actual duplicate handling failed")
                passed("duplicate_image_reuses_owned_observation_without_overwrite")
                chair_id, _ = await save(
                    owner, sa, "A blue chair is next to a table. " + run, "chair"
                )
                b_id, _ = await save(
                    other, sb, "A blue chair is next to a table. " + run, "chair"
                )
                plain_id, _ = await save(owner, sa, "UNEMBEDDED " + run, vector=False)
                passed("authenticated_384d_normalized_model_vector_writes")
                start = time.perf_counter()
                rows = await owner.semantic_search(
                    model.encode("Une chaise bleue"),
                    model.model_id,
                    "Une chaise bleue",
                    limit=10,
                )
                timings["semantic_search_ms"] = round(
                    (time.perf_counter() - start) * 1000, 2
                )
                if (
                    not rows
                    or rows[0]["id"] != chair_id
                    or b_id in [r["id"] for r in rows]
                ):
                    raise AssertionError(
                        "Actual French semantic ranking/isolation failed"
                    )
                passed("real_postgres_cross_language_semantic_retrieval")
                rows_b = await other.semantic_search(
                    model.encode("Une chaise bleue"), model.model_id, limit=20
                )
                if b_id not in [r["id"] for r in rows_b] or any(
                    r["id"] in (chair_id, exit_id, plain_id) for r in rows_b
                ):
                    raise AssertionError("User B semantic isolation failed")
                passed("both_users_read_own_vectors_only")
                since = cutoff
                rows = await owner.semantic_search(
                    model.encode("sortie"), model.model_id, since=since, label="exit"
                )
                if rows:
                    raise AssertionError("Timestamp filter included old exit")
                older = await owner.semantic_search(
                    model.encode("exit"), model.model_id, until=cutoff, label="exit"
                )
                if exit_id not in [r["id"] for r in older]:
                    raise AssertionError("Upper timestamp bound lost older exit")
                rows = await owner.semantic_search(
                    model.encode("chair"), model.model_id, label="chair"
                )
                if not rows or any(r["id"] != chair_id for r in rows):
                    raise AssertionError("Object-label filter failed")
                passed("timestamp_and_object_label_filters")
                if not any(
                    r["id"] == plain_id for r in await owner.search("UNEMBEDDED " + run)
                ):
                    raise AssertionError("Unembedded FTS lost")
                passed("observations_without_embeddings_still_keyword_searchable")
                # Equal real vectors isolate the keyword bonus from cosine and recency.
                same = model.encode("emergency exit")
                kw_id, _ = await save(owner, sa, "EXIT " + run, vector=False)
                neutral_id, _ = await save(owner, sa, "LOBBY " + run, vector=False)
                await owner.embed_observation(kw_id, same, model.model_id)
                await owner.embed_observation(neutral_id, same, model.model_id)
                rows = await owner.semantic_search(
                    same, model.model_id, "EXIT", limit=20
                )
                ids = [r["id"] for r in rows]
                if ids.index(kw_id) >= ids.index(neutral_id):
                    raise AssertionError("Hybrid keyword bonus failed")
                passed("semantic_plus_keyword_ranking")
                previous = runtime.embedder
                runtime.embedder = model
                try:
                    scoped = await retrieval.scoped_search(
                        owner, sa, None, None, "panneau de sortie"
                    )
                    assert exit_id in {r["id"] for r in scoped} and all(
                        r["session_id"] == sa for r in scoped
                    )
                    assert not await retrieval.scoped_search(
                        other, sa, None, None, "panneau de sortie"
                    )
                    assert all("embedding" not in row for row in scoped)
                    passed("session_scoped_cross_language_search_and_owner_isolation")
                finally:
                    runtime.embedder = previous

                direct = await client.get(
                    config.url + "/rest/v1/observations",
                    headers=other.headers,
                    params={"select": "id", "id": "eq." + chair_id},
                )
                direct.raise_for_status()
                if direct.json():
                    raise AssertionError("Direct table RLS leaked another user row")
                blocked = await client.get(
                    config.url
                    + "/storage/v1/object/authenticated/observations/"
                    + a.user_id
                    + "/"
                    + exit_id
                    + ".jpg",
                    headers=other.headers,
                )
                if blocked.status_code == 200:
                    raise AssertionError("Private image RLS leaked bytes")
                if await owner.image(exit_id) != jpeg:
                    raise AssertionError("Owner private image mismatch")
                with pytest.raises(CloudError):
                    await other.embed_observation(chair_id, same, model.model_id)
                with pytest.raises(CloudError):
                    await other.delete(chair_id)
                passed(
                    "cross_user_direct_table_private_storage_vector_update_and_delete_denied"
                )
                anon = await client.post(
                    config.url + "/rest/v1/rpc/search_observations_semantic",
                    headers={"apikey": config.public_key},
                    json={"p_embedding": same, "p_model": model.model_id},
                )
                if anon.status_code not in (401, 403):
                    raise AssertionError("Anonymous RPC must be denied")
                anon_image = await client.get(
                    config.url
                    + "/storage/v1/object/authenticated/observations/"
                    + a.user_id
                    + "/"
                    + exit_id
                    + ".jpg",
                    headers={"apikey": config.public_key},
                )
                anon_rows = await client.get(
                    config.url + "/rest/v1/observations",
                    headers={"apikey": config.public_key},
                    params={"select": "id", "id": "eq." + exit_id},
                )
                if anon_image.status_code == 200 or (
                    anon_rows.status_code == 200 and anon_rows.json()
                ):
                    raise AssertionError("Anonymous private data leakage")
                passed("anonymous_semantic_rpc_table_and_private_storage_denied")
                for vector, identifier in [
                    (same[:-1], model.model_id),
                    ([0.5] + [0.0] * 383, model.model_id),
                    (same, "incorrect-model"),
                ]:
                    with pytest.raises(CloudError):
                        await owner.embed_observation(chair_id, vector, identifier)
                malformed = await client.post(
                    config.url + "/rest/v1/rpc/search_observations_semantic",
                    headers=owner.headers,
                    json={"p_embedding": "not-a-vector", "p_model": model.model_id},
                )
                if malformed.status_code < 400:
                    raise AssertionError("Malformed vector accepted")
                passed(
                    "wrong_dimensions_normalization_model_and_malformed_request_rejected"
                )
                await owner.delete(chair_id)
                if any(
                    r["id"] == chair_id
                    for r in await owner.semantic_search(
                        model.encode("chair"), model.model_id
                    )
                ):
                    raise AssertionError("Deleting row remained searchable")
                passed("queued_delete_hidden_from_semantic_search")
                if (
                    os.getenv("SUPABASE_SECRET_KEY")
                    and os.getenv("RUN_SUPABASE_CLEANUP_INTEGRATION") == "1"
                ):
                    admin = {"apikey": os.environ["SUPABASE_SECRET_KEY"]}
                    result = await client.patch(
                        config.url + "/rest/v1/observations",
                        headers=admin,
                        params={"id": "eq." + exit_id},
                        json={"expires_at": "2000-01-01T00:00:00Z"},
                    )
                    result.raise_for_status()
                    if any(
                        r["id"] == exit_id
                        for r in await owner.semantic_search(
                            model.encode("exit"), model.model_id
                        )
                    ):
                        raise AssertionError("Expired row searchable")
                    passed("expired_observation_hidden_from_semantic_search")
                await owner.end_session(sa)
                await other.end_session(sb)
            finally:
                # Only IDs created by this test; never sweep pre-existing observations.
                jobs = [repo.delete(key) for repo, key in created] + [
                    owner.end_session(sa),
                    other.end_session(sb),
                ]
                results = await asyncio.gather(*jobs, return_exceptions=True)
                if any(isinstance(result, Exception) for result in results):
                    raise RuntimeError("NEW_FIXTURE_CLEANUP_FAILED")

        report = {
            "kind": "actual authorized disposable Supabase Free project, two real Auth users, no production writes",
            "checks_passed": checks,
            "timings": timings,
            "model": model.model_id,
            "real_expired_jwt_test": "Separate experiment: disposable-expired-jwt.json; not asserted by this test",
            "fixture_kind": "authored DB fixtures and synthetic JPEGs, not claimed detector outputs",
        }
        Path("evidence/test-results/disposable-semantic-cloud.json").write_text(
            json.dumps(report, indent=2)
        )

    asyncio.run(scenario())
