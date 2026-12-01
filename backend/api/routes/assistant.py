import os
import time

from fastapi import APIRouter, Depends, Request, WebSocket

from backend.core.dependencies import auth_service, repository, repository_for
from backend.runtime.user_state import state_for
from backend.schemas.assistant import AlertRequest, Question
from backend.services.assistant.question import answer_question

router = APIRouter()


@router.post("/api/ask")
async def ask(body: Question, request: Request, repo=Depends(repository)):
    from backend.services.assistant.turns import connected_turn

    state = state_for(repo.principal)
    state.active_questions += 1
    try:
        return await connected_turn(request, answer_question(body, repo), timeout=30)
    finally:
        state.active_questions -= 1


@router.post("/api/alerts")
async def proactive_alert(body: AlertRequest, repo=Depends(repository)):
    state = state_for(repo.principal)
    active = (
        state.live is not None
        and state.last_rtp_received
        and time.monotonic() - state.last_rtp_received < 2
    )
    batch = state.native.current() if active else None
    event = state.alerts.observe(
        batch,
        time.monotonic(),
        body.language,
        body.enabled,
        state.voice_busy or state.active_questions > 0,
    )
    if event and body.audio:
        if state.voice_active:
            if state.announcements.full():
                state.announcements.get_nowait()
            state.announcements.put_nowait((event, time.monotonic()))
            event["audio_status"] = "QUEUED_GEMINI_LIVE"
        else:
            event["audio_status"] = "GEMINI_LIVE_UNAVAILABLE"
    return {"event": event}


@router.websocket("/api/live")
async def live_conversation(socket: WebSocket):
    if os.getenv("WORLDOUTLOUD_READ_ONLY") == "true":
        await socket.close(code=4403)
        return
    from backend.services.assistant.live import serve

    await serve(
        socket,
        lambda: auth_service(socket.app),
        lambda user: repository_for(socket.app, user),
        state_for,
    )
