import asyncio

import pytest
from fastapi import HTTPException

from backend.api.routes import assistant as assistant_routes
from backend.services.assistant.turns import connected_turn


def test_abandoned_turn_cancels_provider_and_releases_speech_slot():
    async def scenario():
        slot = asyncio.Lock()
        entered = asyncio.Event()
        cancelled = asyncio.Event()

        class Request:
            async def is_disconnected(self):
                await entered.wait()
                return True

        async def work():
            async with slot:
                entered.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    cancelled.set()

        with pytest.raises(HTTPException) as error:
            await connected_turn(Request(), work())
        assert (
            error.value.status_code == 499 and cancelled.is_set() and not slot.locked()
        )

    asyncio.run(scenario())


def test_completed_and_timed_out_turns_clean_the_monitor():
    async def scenario():
        class Request:
            async def is_disconnected(self):
                return False

        async def complete():
            return "actual result"

        async def pending():
            await asyncio.Event().wait()

        assert await connected_turn(Request(), complete()) == "actual result"
        with pytest.raises(HTTPException) as error:
            await connected_turn(Request(), pending(), timeout=0.01)
        assert error.value.status_code == 504

    asyncio.run(scenario())


def test_actual_http_abort_releases_question_turn(monkeypatch, cloud):
    import httpx

    from scripts.evaluate_pipeline import running_server

    async def scenario():
        entered = asyncio.Event()
        cancelled = asyncio.Event()
        workers = []
        slot = asyncio.Lock()

        async def controlled_turn(body, repo):
            async with slot:
                if body.question == "next":
                    return {"accepted_next_turn": True}
                workers.append(asyncio.current_task())
                entered.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    cancelled.set()

        monkeypatch.setattr(assistant_routes, "answer_question", controlled_turn)
        async with running_server() as origin:
            async with httpx.AsyncClient(
                base_url=origin,
                headers={"Authorization": "Bearer user-a"},
                trust_env=False,
            ) as client:
                request = asyncio.create_task(
                    client.post(
                        "/api/ask", json={"question": "pending", "language": "en"}
                    )
                )
                try:
                    await asyncio.wait_for(entered.wait(), 3)
                    request.cancel()
                    await asyncio.gather(request, return_exceptions=True)
                    await asyncio.wait_for(cancelled.wait(), 2)
                    assert not slot.locked()
                    next_turn = await client.post(
                        "/api/ask", json={"question": "next", "language": "en"}
                    )
                    assert (
                        next_turn.status_code == 200
                        and next_turn.json()["accepted_next_turn"]
                    )
                finally:
                    request.cancel()
                    for task in workers:
                        task.cancel()
                    await asyncio.gather(request, *workers, return_exceptions=True)

    asyncio.run(scenario())
