import asyncio
import pytest
from fastapi import HTTPException
from backend.turns import connected_turn


def test_abandoned_turn_cancels_provider_and_releases_speech_slot():
    async def scenario():
        slot=asyncio.Lock();entered=asyncio.Event();cancelled=asyncio.Event()
        class Request:
            async def is_disconnected(self):await entered.wait();return True
        async def work():
            async with slot:
                entered.set()
                try:await asyncio.Event().wait()
                finally:cancelled.set()
        with pytest.raises(HTTPException) as error:await connected_turn(Request(),work())
        assert error.value.status_code==499 and cancelled.is_set() and not slot.locked()
    asyncio.run(scenario())


def test_completed_and_timed_out_turns_clean_the_monitor():
    async def scenario():
        class Request:
            async def is_disconnected(self):return False
        async def complete():return 'actual result'
        async def pending():await asyncio.Event().wait()
        assert await connected_turn(Request(),complete())=='actual result'
        with pytest.raises(HTTPException) as error:await connected_turn(Request(),pending(),timeout=.01)
        assert error.value.status_code==504
    asyncio.run(scenario())
