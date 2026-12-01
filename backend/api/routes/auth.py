import asyncio
import hashlib
import logging
import time

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from backend.core.dependencies import auth_service, repository
from backend.repositories.supabase_repository import checked
from backend.runtime.user_state import states
from backend.schemas.auth import Login, Refresh

router = APIRouter()


@router.post("/api/auth/login")
async def login(body: Login, request: Request):
    result = await auth_service(request.app).token("password", body.model_dump())
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@router.post("/api/auth/refresh")
async def refresh(body: Refresh, request: Request):
    result = await auth_service(request.app).token("refresh_token", body.model_dump())
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@router.post("/api/auth/logout")
async def logout(request: Request, repo=Depends(repository)):
    started = time.monotonic()
    logging.getLogger("uvicorn.error").info("WOL signout: closing user peers")
    state = states.get(repo.principal.user_id)
    if state:
        fingerprint = hashlib.sha256(repo.principal.token.encode()).hexdigest()
        await asyncio.gather(
            *(
                pc.close()
                for pc in list(state.peers)
                if getattr(pc, "wol_token_hash", None) == fingerprint
            )
        )
    auth_service(request.app).cache.pop(
        hashlib.sha256(repo.principal.token.encode()).hexdigest(), None
    )
    logging.getLogger("uvicorn.error").info(
        "WOL signout: provider request after %.2fs", time.monotonic() - started
    )
    await checked(
        request.app.state.http,
        "POST",
        repo.config.url + "/auth/v1/logout",
        headers=repo.headers,
        params={"scope": "local"},
    )
    logging.getLogger("uvicorn.error").info(
        "WOL signout: complete after %.2fs", time.monotonic() - started
    )
    return {"signed_out": True}
