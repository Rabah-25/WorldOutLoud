import asyncio
from datetime import datetime
from uuid import UUID

import cv2
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from backend.core.dependencies import repository
from backend.repositories.supabase_repository import CloudError
from backend.services.memory.retrieval import retrieve, scoped_search
from backend.services.vision.privacy import protected_jpeg

router = APIRouter()


@router.get("/api/observations")
async def observations(
    q: str = "",
    since: datetime | None = None,
    until: datetime | None = None,
    label: str = "",
    session_id: UUID | None = None,
    repo=Depends(repository),
):
    if len(q) > 500 or len(label) > 80:
        raise HTTPException(422, "Search limit exceeded")
    if any(value and value.tzinfo is None for value in (since, until)) or (
        since and until and since > until
    ):
        raise HTTPException(422, "Use ordered timezone-aware timestamps")
    if session_id:
        return await scoped_search(
            repo,
            session_id,
            since.isoformat() if since else None,
            until.isoformat() if until else None,
            q,
            label,
        )
    return await retrieve(
        repo,
        q,
        since.isoformat() if since else None,
        until.isoformat() if until else None,
        label,
    )


@router.get("/api/sessions")
async def sessions(repo=Depends(repository)):
    return await repo.sessions()


@router.get("/api/questions")
async def questions(repo=Depends(repository)):
    return await repo.history()


@router.get("/api/observations/{key}/image")
async def image(key: UUID, repo=Depends(repository)):
    raw = await repo.image(key)
    try:
        jpeg = await asyncio.to_thread(protected_jpeg, raw)
    except (ValueError, cv2.error):
        raise CloudError("PRIVACY_PROCESSING_FAILED") from None
    return Response(
        jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"}
    )


@router.delete("/api/observations/{key}", status_code=202)
async def delete(key: UUID, repo=Depends(repository)):
    await repo.delete(key)
    return {
        "id": str(key),
        "status": "deleting",
        "storage_cleanup": "queued_in_Supabase",
    }
