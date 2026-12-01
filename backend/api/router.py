from fastapi import APIRouter

from backend.api.routes import assistant, auth, memory, quest, streaming, system


router = APIRouter()
router.include_router(system.router)
router.include_router(auth.router)
router.include_router(quest.router)
router.include_router(memory.router)
router.include_router(streaming.router)
router.include_router(assistant.router)
