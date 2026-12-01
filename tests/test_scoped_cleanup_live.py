"""Actual disposable Storage deletion/finalization of one fixture; no global sweep."""

import asyncio
import os
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest

from backend.repositories.supabase_repository import AuthService, SupabaseRepository
from backend.services.memory.cleanup import cleanup_jobs


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_SCOPED_CLEANUP_INTEGRATION") != "1",
    reason="Explicit disposable fixture-only cleanup and secret key required",
)
def test_real_fixture_storage_purge_without_project_wide_claim():
    async def scenario():
        from tests_target_guard import disposable_config

        config = disposable_config()
        admin = {"apikey": os.environ["SUPABASE_SECRET_KEY"]}
        async with httpx.AsyncClient(timeout=20) as client:
            principal = await AuthService(config, client).verify(
                os.environ["SUPABASE_TEST_TOKEN_A"]
            )
            repo = SupabaseRepository(config, client, principal)
            session = await repo.start_session(
                "web", "Generated scoped cleanup fixture"
            )
            key = None
            purged = False
            try:
                import cv2
                import numpy as np

                jpeg = cv2.imencode(".jpg", np.zeros((64, 64, 3), np.uint8))[
                    1
                ].tobytes()
                key = (
                    await repo.save(jpeg, "Generated cleanup fixture", [], 100, session)
                )["id"]
                await repo.delete(key)
                assert not any(
                    r["id"] == key
                    for r in await repo.search("Generated cleanup fixture")
                )
                query = {
                    "observation_id": "eq." + key,
                    "user_id": "eq." + principal.user_id,
                }
                response = await client.get(
                    config.url + "/rest/v1/storage_cleanup_jobs",
                    headers=admin,
                    params=query,
                )
                response.raise_for_status()
                jobs = response.json()
                assert len(jobs) == 1
                # Respect the real in-flight-upload grace; no deadline or other row is altered.
                due = datetime.fromisoformat(
                    jobs[0]["not_before"].replace("Z", "+00:00")
                )
                await asyncio.sleep(
                    max(0, (due - datetime.now(timezone.utc)).total_seconds()) + 0.2
                )
                lease = str(uuid4())
                leased = await client.patch(
                    config.url + "/rest/v1/storage_cleanup_jobs",
                    headers={**admin, "Prefer": "return=representation"},
                    params={**query, "lease_token": "is.null"},
                    json={
                        "lease_token": lease,
                        "lease_until": (
                            datetime.now(timezone.utc) + timedelta(minutes=1)
                        ).isoformat(),
                    },
                )
                leased.raise_for_status()
                jobs = leased.json()
                assert len(jobs) == 1
                assert (await cleanup_jobs(config, client, admin["apikey"], jobs))[
                    "completed"
                ] == 1
                rows = await client.get(
                    config.url + "/rest/v1/observations",
                    headers=admin,
                    params={"id": "eq." + key, "select": "id"},
                )
                rows.raise_for_status()
                assert rows.json() == []
                image = await client.get(
                    config.url
                    + "/storage/v1/object/authenticated/observations/"
                    + principal.user_id
                    + "/"
                    + key
                    + ".jpg",
                    headers=admin,
                )
                assert image.status_code != 200
                purged = True
            finally:
                await repo.end_session(session)
                if key and not purged:
                    await repo.delete(key)

    asyncio.run(scenario())
