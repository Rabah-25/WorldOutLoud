"""Supabase durable retention worker. No local jobs, DB, images or deletion journal."""

import asyncio
import os

import httpx
from dotenv import load_dotenv

from backend.repositories.supabase_repository import CloudError, Config, checked


def cleanup_secret_key():
    if (
        os.getenv("CLEANUP_ENABLED", "true") != "true"
        or os.getenv("WORLDOUTLOUD_READ_ONLY") == "true"
    ):
        raise CloudError("SUPABASE_CLEANUP_DISABLED")
    key = os.getenv("SUPABASE_SECRET_KEY", "")
    validate_secret_key(key)
    return key


def validate_secret_key(key):
    if not key:
        raise CloudError("SUPABASE_CLEANUP_NOT_CONFIGURED")
    if (
        not key.startswith("sb_secret_")
        or len(key) <= len("sb_secret_")
        or any(c.isspace() for c in key)
    ):
        raise CloudError("SUPABASE_CLEANUP_INVALID_SECRET_KEY")


def cleanup_configured():
    try:
        cleanup_secret_key()
        return True
    except CloudError:
        return False


async def cleanup_batch(config, client, service_key):
    validate_secret_key(service_key)
    headers = {"apikey": service_key}

    async def rpc(name, payload):
        result = await checked(
            client,
            "POST",
            config.url + "/rest/v1/rpc/" + name,
            headers=headers,
            json=payload,
        )
        return result.json() if result.content else None

    jobs = await rpc("cleanup_claim", {"p_limit": 50})
    return await cleanup_jobs(config, client, service_key, jobs)


async def cleanup_jobs(config, client, service_key, jobs):
    """Process at most 50 already leased database jobs; caller owns their acquisition."""
    validate_secret_key(service_key)
    if len(jobs) > 50:
        raise CloudError("SUPABASE_CLEANUP_BATCH_TOO_LARGE")
    headers = {"apikey": service_key}

    async def rpc(name, payload):
        result = await checked(
            client,
            "POST",
            config.url + "/rest/v1/rpc/" + name,
            headers=headers,
            json=payload,
        )
        return result.json() if result.content else None

    completed = 0
    for job in jobs:
        try:
            # Repeating Storage DELETE after a crash is safe, including an empty prefix result.
            await checked(
                client,
                "DELETE",
                config.url + "/storage/v1/object/observations",
                headers=headers,
                json={"prefixes": [job["image_path"]]},
            )
            await rpc(
                "cleanup_complete", {"p_job": job["id"], "p_lease": job["lease_token"]}
            )
            completed += 1
        except CloudError as error:
            try:
                await rpc(
                    "cleanup_retry",
                    {
                        "p_job": job["id"],
                        "p_lease": job["lease_token"],
                        "p_error": error.code,
                    },
                )
            except CloudError:
                pass  # The database lease expires, so a later worker can retry.
    return {
        "claimed": len(jobs),
        "completed": completed,
        "pending_retry": len(jobs) - completed,
    }


async def main():
    load_dotenv()
    key = cleanup_secret_key()
    async with httpx.AsyncClient(timeout=20) as client:
        print(await cleanup_batch(Config.environment(), client, key))


if __name__ == "__main__":
    asyncio.run(main())
