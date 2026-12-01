import asyncio

import httpx
import pytest

from backend.repositories.supabase_repository import (
    AuthService,
    CloudError,
    Config,
    checked,
)


@pytest.mark.parametrize("http_status", [401, 403])
def test_rejected_identity_is_401_but_rls_denials_remain_403(http_status):
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    http_status, json={"private": "not exported"}
                )
            )
        ) as client:
            auth = AuthService(
                Config("https://fixture.supabase.co", "sb_publishable_fixture"), client
            )
            with pytest.raises(CloudError) as rejected:
                await auth.verify("authored-expired-token")
            assert (
                rejected.value.code == "AUTH_INVALID" and rejected.value.status == 401
            )
            with pytest.raises(CloudError) as database:
                await checked(
                    client, "GET", "https://fixture.supabase.co/rest/v1/observations"
                )
            assert database.value.status == http_status

    asyncio.run(run())
