from uuid import UUID

import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Request

from backend.core.dependencies import auth_service, authenticate, repository
from backend.runtime.user_state import state_for
from backend.schemas.streaming import Offer
from backend.services.streaming.rtc_config import ice_settings
from backend.services.streaming.webrtc import close_peer, negotiate
from backend.services.vision.frame_processing import process_frame

router = APIRouter()


@router.post("/api/frame")
async def frame(request: Request, repo=Depends(repository)):
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 2_000_000:
            raise HTTPException(413, "Frame limit 2 MB")
    picture = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if picture is None or picture.shape[0] * picture.shape[1] > 16_000_000:
        raise HTTPException(422, "Invalid image")
    state = state_for(repo.principal)
    if state.session is None:
        state.session = await repo.start_session()
    await process_frame(picture, repo, state, state.session, strict=True)
    return state.metrics


@router.get("/api/rtc/config")
async def rtc_config(user=Depends(authenticate)):
    return ice_settings()


@router.post("/api/rtc")
async def rtc(offer: Offer, request: Request, repo=Depends(repository)):
    return await negotiate(offer, repo, lambda: auth_service(request.app))


@router.delete("/api/rtc/{peer_id}")
async def stop_peer(peer_id: UUID, user=Depends(authenticate)):
    return await close_peer(peer_id, user)
