import asyncio

import httpx
import pytest

from backend.repositories.supabase_repository import CloudError, Config
from backend.services.memory.cleanup import (
    cleanup_batch,
    cleanup_configured,
    cleanup_secret_key,
)


def test_read_only_preview_disables_cleanup_even_if_enabled(monkeypatch):
    monkeypatch.setenv("WORLDOUTLOUD_READ_ONLY", "true")
    monkeypatch.setenv("CLEANUP_ENABLED", "true")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_test_key")
    with pytest.raises(CloudError, match="SUPABASE_CLEANUP_DISABLED"):
        cleanup_secret_key()
    assert not cleanup_configured()


def test_secret_environment_has_no_legacy_fallback(monkeypatch):
    monkeypatch.setenv("CLEANUP_ENABLED", "true")
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "legacy-jwt")
    assert not cleanup_configured()
    with pytest.raises(CloudError, match="SUPABASE_CLEANUP_NOT_CONFIGURED"):
        cleanup_secret_key()
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_test_key")
    assert cleanup_configured()
    assert cleanup_secret_key() == "sb_secret_test_key"


@pytest.mark.parametrize(
    "key", ["", "legacy-jwt", "sb_publishable_test", "sb_secret_", "sb_secret_bad key"]
)
def test_invalid_secret_never_contacts_provider(monkeypatch, key):
    monkeypatch.setenv("SUPABASE_SECRET_KEY", key)
    assert not cleanup_configured()

    async def scenario():
        def unexpected(request):
            pytest.fail("Invalid credential must not contact provider")

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(unexpected)
        ) as client:
            with pytest.raises(CloudError):
                await cleanup_batch(
                    Config("https://mock.supabase.co", "public"), client, key
                )

    asyncio.run(scenario())


@pytest.mark.parametrize("fail_delete", [False, True])
def test_secret_is_only_in_apikey_for_every_cleanup_request(fail_delete):
    requests = []

    def handle(request):
        requests.append(request)
        assert request.headers["apikey"] == "sb_secret_test_key"
        assert "authorization" not in request.headers
        operation = request.url.path.rsplit("/", 1)[-1]
        if operation == "cleanup_claim":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": "job",
                        "lease_token": "lease",
                        "image_path": "owner/image.jpg",
                    }
                ],
            )
        if request.method == "DELETE":
            return httpx.Response(
                503 if fail_delete else 200,
                json={"message": "unavailable"} if fail_delete else [],
            )
        return httpx.Response(204)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            result = await cleanup_batch(
                Config("https://mock.supabase.co", "public"),
                client,
                "sb_secret_test_key",
            )
            assert result["pending_retry"] == int(fail_delete)

    asyncio.run(scenario())
    assert len(requests) == 3
    assert requests[-1].url.path.endswith(
        "cleanup_retry" if fail_delete else "cleanup_complete"
    )


def test_api_configuration_reports_only_valid_secret(client, monkeypatch):
    monkeypatch.setenv("CLEANUP_ENABLED", "true")
    for value, expected in [
        ("", False),
        ("legacy-jwt", False),
        ("sb_secret_test_key", True),
    ]:
        monkeypatch.setenv("SUPABASE_SECRET_KEY", value)
        result = client.get("/api/config")
        assert result.status_code == 200
        assert result.json()["cleanup_configured"] is expected
        assert "sb_secret_test_key" not in result.text


def test_read_only_switch_blocks_worker_even_with_real_format_key(monkeypatch):
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_test_key")
    monkeypatch.setenv("CLEANUP_ENABLED", "false")
    assert not cleanup_configured()
    with pytest.raises(CloudError, match="SUPABASE_CLEANUP_DISABLED"):
        cleanup_secret_key()
