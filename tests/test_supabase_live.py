"""REAL cloud test. Explicit disposable project + two pre-created Auth users required."""

import asyncio
import os
import secrets
import time

import httpx
import pytest

from backend.repositories.supabase_repository import (
    AuthService,
    CloudError,
    Config,
    SupabaseRepository,
)


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_INTEGRATION") != "1",
    reason="BLOCKED: authorized disposable Supabase project and two user JWTs not supplied",
)
def test_real_supabase_owner_isolation_and_private_storage():
    async def scenario():
        from tests_target_guard import disposable_config

        config = disposable_config()
        async with httpx.AsyncClient(timeout=20) as client:
            auth = AuthService(config, client)
            a = await auth.verify(os.environ["SUPABASE_TEST_TOKEN_A"])
            b = await auth.verify(os.environ["SUPABASE_TEST_TOKEN_B"])
            assert a.user_id != b.user_id
            owner = SupabaseRepository(config, client, a)
            other = SupabaseRepository(config, client, b)
            session = await owner.start_session("web", "Explicit integration test")
            # Real synthetic JPEG, unique per run. No people or personal imagery.
            import cv2
            import numpy as np

            jpeg = cv2.imencode(
                ".jpg", np.random.default_rng().integers(0, 255, (64, 64, 3), np.uint8)
            )[1].tobytes()
            label = "integration-" + secrets.token_hex(5)
            key = None
            try:
                result = await owner.save(
                    jpeg,
                    label,
                    [
                        {
                            "label": label,
                            "confidence": 0.9,
                            "box": [0, 0, 10, 10],
                            "distance_m": None,
                        }
                    ],
                    100,
                    session,
                )
                key = result["id"]
                assert result["saved"]
                assert await owner.image(key) == jpeg
                assert any(row["id"] == key for row in await owner.search(label))
                assert not await other.search(label)
                rows = await owner.session_evidence(session, query=label)
                assert [r["id"] for r in rows] == [key] and rows[0][
                    "session_id"
                ] == session
                extra = await owner.start_session("web", "Second isolated test session")
                extra_key = None
                try:
                    assert not await owner.session_evidence(extra, query=label)
                    extra_key = (await owner.save(jpeg, label, [], 100, extra))["id"]
                    assert extra_key != key
                    assert [
                        r["id"]
                        for r in await owner.session_evidence(extra, query=label)
                    ] == [extra_key]
                finally:
                    if extra_key:
                        await owner.delete(extra_key)
                    await owner.end_session(extra)
                assert not await other.session_evidence(session, query=label)
                assert not await owner.session_evidence(
                    session, until="2000-01-01T00:00:00Z", query=label
                )
                direct = await client.get(
                    config.url + "/rest/v1/observations",
                    headers=other.headers,
                    params={"select": "id", "id": "eq." + key},
                )
                assert (
                    direct.status_code == 200 and direct.json() == []
                )  # Actual PostgreSQL SELECT RLS.
                direct_image = await client.get(
                    config.url
                    + "/storage/v1/object/authenticated/observations/"
                    + a.user_id
                    + "/"
                    + key
                    + ".jpg",
                    headers=other.headers,
                )
                assert (
                    direct_image.status_code != 200
                )  # Actual Storage RLS, not only a backend path check.
                with pytest.raises(CloudError):
                    await other.image(key)
                with pytest.raises(CloudError):
                    await other.delete(key)
                await owner.question(
                    "What sign?", label, "en", [key], "integration-test"
                )
                assert any(row["answer"] == label for row in await owner.history())
            finally:
                await owner.end_session(session)
                if key:
                    await owner.delete(
                        key
                    )  # Durable deletion; two-minute grace applies.

    asyncio.run(scenario())


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_CLEANUP_INTEGRATION") != "1",
    reason="BLOCKED: disposable project, service-role cleanup key and explicit cleanup opt-in required",
)
def test_real_retention_removes_metadata_and_storage_bytes():
    async def scenario():
        from tests_target_guard import disposable_config

        from backend.services.memory.cleanup import cleanup_batch

        config = disposable_config()
        expected = os.environ["SUPABASE_TEST_PROJECT_REF"]
        assert config.url == "https://" + expected + ".supabase.co", (
            "Use only the explicitly designated disposable test project"
        )
        service_key = os.environ["SUPABASE_SECRET_KEY"]
        admin = {"apikey": service_key}
        async with httpx.AsyncClient(timeout=20) as client:
            auth = AuthService(config, client)
            user = await auth.verify(os.environ["SUPABASE_TEST_TOKEN_A"])
            repo = SupabaseRepository(config, client, user)
            session = await repo.start_session("web", "Explicit retention integration")
            import cv2
            import numpy as np

            jpeg = cv2.imencode(
                ".jpg", np.random.default_rng().integers(0, 255, (64, 64, 3), np.uint8)
            )[1].tobytes()
            key = (await repo.save(jpeg, "retention test", [], 100, session))["id"]
            # Expire ONLY this test's row. The worker operates the dedicated test bucket.
            changed = await client.patch(
                config.url + "/rest/v1/observations",
                headers=admin,
                params={"id": "eq." + key},
                json={"expires_at": "2000-01-01T00:00:00Z"},
            )
            changed.raise_for_status()
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                await cleanup_batch(config, client, service_key)
                remaining = await client.get(
                    config.url + "/rest/v1/observations",
                    headers=admin,
                    params={"select": "id", "id": "eq." + key},
                )
                remaining.raise_for_status()
                if not remaining.json():
                    break
                await asyncio.sleep(5)
            assert remaining.json() == [], (
                "Cleanup did not finalize within the bounded test window"
            )
            asset = await client.get(
                config.url
                + "/storage/v1/object/authenticated/observations/"
                + user.user_id
                + "/"
                + key
                + ".jpg",
                headers=admin,
            )
            assert asset.status_code != 200, "Private storage bytes still retrievable"

    asyncio.run(scenario())
