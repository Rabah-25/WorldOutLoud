import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from backend.core.dependencies import authenticate, repository
from backend.runtime.user_state import state_for
from backend.schemas.quest import CaptureTelemetry, NativeBatch

router = APIRouter()


@router.post("/api/quest/telemetry")
async def quest_telemetry(batch: CaptureTelemetry, repo=Depends(repository)):
    state = state_for(repo.principal)
    state.capture_telemetry = {
        **batch.model_dump(mode="json"),
        "reported_at": datetime.now(timezone.utc).isoformat(),
        "received_monotonic": time.monotonic(),
    }
    return {"accepted": True}


@router.post("/api/quest/observations")
async def native_observations(batch: NativeBatch, user=Depends(authenticate)):
    if not state_for(user).native.update(batch):
        raise HTTPException(409, "STALE_NATIVE_SEQUENCE")
    return {
        "accepted": batch.sequence,
        "persistent": False,
    }  # Persist only with selected useful frames.


@router.get("/api/quest/observations")
async def current_native(user=Depends(authenticate)):
    return {"observation": state_for(user).native.current()}
