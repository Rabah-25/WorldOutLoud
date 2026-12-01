import asyncio

import httpx
import pytest
from conftest import USER_A, USER_B

from backend.repositories.supabase_repository import (
    AuthService,
    CloudError,
    Config,
    Principal,
    SupabaseRepository,
)
from backend.services.memory.cleanup import cleanup_batch


def run(coroutine):
    return asyncio.run(coroutine)


def test_project_pin_rejects_accidental_project_switch(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://disposable-example.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "public-test-key")
    monkeypatch.setenv("SUPABASE_EXPECTED_PROJECT_REF", "disposable-example")
    assert Config.environment().url == "https://disposable-example.supabase.co"
    monkeypatch.setenv("SUPABASE_URL", "https://different-project.supabase.co")
    with pytest.raises(CloudError, match="SUPABASE_PROJECT_MISMATCH"):
        Config.environment()


async def repository_case(cloud, action):
    async with httpx.AsyncClient(transport=httpx.MockTransport(cloud.handle)) as client:
        config = Config("https://mock.supabase.co", "public-test-key")
        repo = SupabaseRepository(config, client, Principal(USER_A, "user-a"))
        other = SupabaseRepository(config, client, Principal(USER_B, "user-b"))
        return await action(repo, other, client, config)


def test_auth_provider_validation_and_rejection(cloud):
    async def scenario(a, b, client, config):
        auth = AuthService(config, client)
        assert (await auth.verify("user-a")).user_id == USER_A
        with pytest.raises(CloudError) as error:
            await auth.verify("forged-user-id")
        assert error.value.status == 401
        assert (
            await auth.token(
                "password", {"email": "a@example.test", "password": "valid-password"}
            )
        )["access_token"] == "user-a"

    run(repository_case(cloud, scenario))


def test_selected_upload_ocr_objects_search_history_and_isolation(cloud):
    async def scenario(repo, other, client, config):
        session = await repo.start_session("quest", "My headset")
        objects = [
            {
                "label": "chair",
                "confidence": 0.9,
                "box": [1, 2, 30, 40],
                "distance_m": 1.2,
                "distance_status": "approximate_current_depth",
            }
        ]
        result = await repo.save(
            b"jpeg", "SORTIE", objects, 120, session, {"selector": "test"}
        )
        key = result["id"]
        assert result["saved"]
        assert (await repo.search("SORTIE"))[0]["objects"][0]["confidence"] == 0.9
        assert (await repo.search(label="chair"))[0]["text"] == "SORTIE"
        assert await repo.search(since="9999-01-01T00:00:00Z") == []
        assert await other.search() == []
        assert await repo.image(key) == b"jpeg"
        with pytest.raises(CloudError):
            await other.image(key)
        with pytest.raises(CloudError):
            await other.delete(key)
        await repo.question("sign?", "SORTIE", "fr", [key], "test")
        assert len(await repo.history()) == 1 and await other.history() == []
        assert all(
            headers.get("apikey") != "sb_secret_test_key"
            for _, _, headers in cloud.requests
        )

    run(repository_case(cloud, scenario))


def test_duplicate_frames_are_not_uploaded_twice(cloud):
    async def scenario(repo, other, client, config):
        session = await repo.start_session()
        first = await repo.save(b"jpeg", "", [], 100, session)
        second = await repo.save(b"jpeg", "", [], 100, session)
        assert first["saved"] and second["duplicate"] and not second["saved"]
        assert len(cloud.images) == 1 and len(cloud.rows) == 1

    run(repository_case(cloud, scenario))


@pytest.mark.parametrize(
    "operation,status",
    [
        ("reserve_observation", 503),
        ("storage-POST", 429),
        ("finalize_observation", 503),
        ("storage-POST", 507),
    ],
)
def test_partial_upload_failures_leave_retryable_cloud_intent(cloud, operation, status):
    async def scenario(repo, other, client, config):
        session = await repo.start_session()
        cloud.fail(operation, status)
        with pytest.raises(CloudError):
            await repo.save(b"jpeg", "", [], 100, session)
        if operation == "reserve_observation":
            assert not cloud.rows and not cloud.images
            return
        assert all(row["status"] == "pending" for row in cloud.rows.values())
        for row in cloud.rows.values():
            row["stale_pending"] = True
        result = await cleanup_batch(config, client, "sb_secret_test_key")
        assert result["completed"] == 1 and not cloud.rows and not cloud.images

    run(repository_case(cloud, scenario))


@pytest.mark.parametrize("operation", ["storage-DELETE", "cleanup_complete"])
def test_deletion_and_retention_retry_after_partial_failure(cloud, operation):
    async def scenario(repo, other, client, config):
        session = await repo.start_session()
        key = (await repo.save(b"jpeg", "EXIT", [], 100, session))["id"]
        await repo.question("q", "a", "en", [key], "test")
        await repo.delete(key)
        await repo.delete(key)
        assert await repo.search() == []
        with pytest.raises(CloudError):
            await repo.image(key)
        cloud.fail(operation)
        first = await cleanup_batch(config, client, "sb_secret_test_key")
        assert first["pending_retry"] == 1 and cloud.jobs
        second = await cleanup_batch(config, client, "sb_secret_test_key")
        assert (
            second["completed"] == 1
            and not cloud.images
            and not cloud.rows
            and not cloud.jobs
        )
        assert (await repo.history())[0]["evidence"] == []
        assert (await cleanup_batch(config, client, "sb_secret_test_key"))[
            "claimed"
        ] == 0

    run(repository_case(cloud, scenario))


def test_expired_observation_removes_image_and_metadata(cloud):
    async def scenario(repo, other, client, config):
        session = await repo.start_session()
        key = (await repo.save(b"jpeg", "", [], 100, session))["id"]
        cloud.rows[key]["expired"] = True
        assert (await cleanup_batch(config, client, "sb_secret_test_key"))[
            "completed"
        ] == 1
        assert not cloud.images and not cloud.rows

    run(repository_case(cloud, scenario))


def test_connection_failure_and_oversized_image_do_not_persist(cloud):
    async def scenario(repo, other, client, config):
        with pytest.raises(CloudError) as error:
            await repo.save(b"x" * 150001, "", [], 100, "unused")
        assert error.value.status == 413 and not cloud.rows

        def offline(request):
            raise httpx.ConnectError("private details", request=request)

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(offline)
        ) as offline_client:
            offline_repo = SupabaseRepository(config, offline_client, repo.principal)
            with pytest.raises(CloudError) as error:
                await offline_repo.search()
            assert str(error.value) == "SUPABASE_CONNECTION_FAILED"

    run(repository_case(cloud, scenario))


def test_ambiguous_upload_timeout_and_orphan_reconciliation(cloud):
    async def scenario(repo, other, client, config):
        session = await repo.start_session()

        def ambiguous(request):
            response = cloud.handle(request)
            if request.method == "POST" and "/storage/v1/object/" in request.url.path:
                raise httpx.ReadTimeout("response lost after upload", request=request)
            return response

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(ambiguous)
        ) as temporary:
            writer = SupabaseRepository(config, temporary, repo.principal)
            with pytest.raises(CloudError):
                await writer.save(b"jpeg", "", [], 100, session)
        assert cloud.images and next(iter(cloud.rows.values()))["status"] == "pending"
        for row in cloud.rows.values():
            row["stale_pending"] = True
        cloud.images[USER_A + "/orphan.jpg"] = b"orphan"
        result = await cleanup_batch(config, client, "sb_secret_test_key")
        assert result["completed"] == 2 and not cloud.rows and not cloud.images

    run(repository_case(cloud, scenario))


def test_identical_image_is_a_new_event_in_a_different_camera_session(cloud):
    async def scenario():
        from conftest import USER_A

        from backend.repositories.supabase_repository import (
            Config,
            Principal,
            SupabaseRepository,
        )

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(cloud.handle)
        ) as client:
            repo = SupabaseRepository(
                Config("https://mock.supabase.co", "public"),
                client,
                Principal(USER_A, "user-a"),
            )
            a = await repo.start_session()
            b = await repo.start_session()
            first = await repo.save(b"jpeg", "SORTIE", [], 100, a)
            repeat = await repo.save(b"jpeg", "SORTIE", [], 100, a)
            other = await repo.save(b"jpeg", "SORTIE", [], 100, b)
            assert repeat["duplicate"] and repeat["id"] == first["id"]
            assert other["saved"] and other["id"] != first["id"]
            assert [r["id"] for r in await repo.session_evidence(b)] == [other["id"]]

    asyncio.run(scenario())
