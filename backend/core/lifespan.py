"""Own the pooled cloud client and clean up active work on shutdown."""

import asyncio
from contextlib import asynccontextmanager

import httpx

from backend.repositories.supabase_repository import AuthService, CloudError, Config
from backend.runtime.user_state import states
from backend.services.memory.cleanup import cleanup_secret_key


def cloud_http_client():
    return httpx.AsyncClient(timeout=20, limits=httpx.Limits(max_connections=16))


@asynccontextmanager
async def lifespan(application):
    async with cloud_http_client() as client:
        application.state.http = client
        application.state.auth = None
        application.state.cleanup_error = "SUPABASE_CLEANUP_NOT_CONFIGURED"
        try:
            application.state.auth = AuthService(Config.environment(), client)
        except CloudError:
            pass  # API exposes configuration failure; never starts a local database.

        async def retention():
            from backend.services.memory.cleanup import cleanup_batch

            while True:
                try:
                    key = cleanup_secret_key()
                    result = await cleanup_batch(Config.environment(), client, key)
                    application.state.cleanup_error = (
                        "CLEANUP_PENDING_RETRY" if result["pending_retry"] else None
                    )
                except CloudError as error:
                    application.state.cleanup_error = error.code
                await asyncio.sleep(60)

        job = asyncio.create_task(retention())
        try:
            yield
        finally:
            job.cancel()
            for state in list(states.values()):
                for task in list(state.tasks):
                    task.cancel()
                await asyncio.gather(*(pc.close() for pc in list(state.peers)))
            states.clear()
            await asyncio.gather(job, return_exceptions=True)
