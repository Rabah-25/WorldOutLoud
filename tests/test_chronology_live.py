"""Real disposable saved events with authored labels, not model-accuracy evidence."""

import asyncio
import os
from datetime import datetime, timedelta, timezone

import cv2
import httpx
import numpy as np
import pytest

from backend.repositories.supabase_repository import AuthService, SupabaseRepository
from backend.schemas.assistant import Question
from backend.services.assistant.question import answer_question


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_INTEGRATION") != "1",
    reason="Authorized disposable account required for stored chronological recall",
)
def test_real_stored_english_french_chronology_and_deleted_evidence(monkeypatch):
    async def scenario():
        from tests_target_guard import disposable_config

        config = disposable_config()
        async with httpx.AsyncClient(timeout=20) as client:
            user = await AuthService(config, client).verify(
                os.environ["SUPABASE_TEST_TOKEN_A"]
            )
            repo = SupabaseRepository(config, client, user)
            session = await repo.start_session(
                "web", "Generated temporal fixtures; authored labels"
            )
            keys = []
            try:
                start = datetime.now(timezone.utc) - timedelta(seconds=90)
                for index, label in enumerate(("book", "bottle", "chair", "backpack")):
                    jpeg = cv2.imencode(
                        ".jpg", np.full((64, 64, 3), index * 50, np.uint8)
                    )[1].tobytes()
                    key = (
                        await repo.save(
                            jpeg,
                            "EXIT ROOM 204" if index == 0 else "",
                            [
                                {
                                    "label": label,
                                    "confidence": 0.9,
                                    "box": [1, 1, 20, 20],
                                    "distance_status": "unavailable",
                                }
                            ],
                            100,
                            session,
                            captured_at=(
                                start + timedelta(seconds=(0, 1, 60, 61)[index])
                            ).isoformat(),
                        )
                    )["id"]
                    keys.append(key)
                for lang, question in [
                    ("en", "What did we see before the chair?"),
                    ("fr", "Que voyions-nous avant la chaise ?"),
                ]:
                    response = await answer_question(
                        Question(question=question, language=lang, session_id=session),
                        repo,
                    )
                    assert (
                        response["evidence"] == keys[:2]
                        and response["intent"] == "chronology"
                    )

                # Real stored UTC timestamps; advance only the question clock, not capture/DB clocks.
                class QuestionClock(datetime):
                    @classmethod
                    def now(cls, tz=None):
                        return start + timedelta(minutes=5)

                with monkeypatch.context() as patch:
                    patch.setattr(
                        "backend.services.assistant.question.datetime", QuestionClock
                    )
                    for lang, question in [
                        ("en", "What did I see five minutes ago?"),
                        ("fr", "Qu'est-ce que j'ai vu il y a cinq minutes ?"),
                    ]:
                        response = await answer_question(
                            Question(
                                question=question, language=lang, session_id=session
                            ),
                            repo,
                        )
                        assert set(response["evidence"]) == set(keys[:2])
                response = await answer_question(
                    Question(
                        question="Where did you last see my backpack?",
                        session_id=session,
                    ),
                    repo,
                )
                assert (
                    response["evidence"] == keys[3:4]
                    and "location is not known" in response["answer"]
                )
                response = await answer_question(
                    Question(
                        question="What did the previous sign say?", session_id=session
                    ),
                    repo,
                )
                assert response["evidence"] == keys[:1] and "204" in response["answer"]
                await repo.delete(keys[0])
                response = await answer_question(
                    Question(
                        question="What did we see before the chair?", session_id=session
                    ),
                    repo,
                )
                assert response["evidence"] == keys[1:2]
            finally:
                for key in keys:
                    await repo.delete(key)
                await repo.end_session(session)
                await repo.end_session(session)

    asyncio.run(scenario())
