"""Cancel an abandoned HTTP turn instead of letting it block the next voice request."""

import asyncio

from fastapi import HTTPException


async def connected_turn(request, work, timeout=45):
    async def disconnected():
        # Official Request API: https://www.starlette.io/requests/#body
        while not await request.is_disconnected():
            await asyncio.sleep(0.1)

    task = asyncio.create_task(work)
    watcher = asyncio.create_task(disconnected())
    try:
        async with asyncio.timeout(timeout):
            finished, _ = await asyncio.wait(
                (task, watcher), return_when=asyncio.FIRST_COMPLETED
            )
            if task in finished:
                return await task
            raise HTTPException(499, "CLIENT_DISCONNECTED")
    except TimeoutError:
        raise HTTPException(504, "TURN_TIMEOUT") from None
    finally:
        for job in (task, watcher):
            if not job.done():
                job.cancel()
        await asyncio.gather(task, watcher, return_exceptions=True)
