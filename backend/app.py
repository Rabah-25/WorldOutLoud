"""Public Uvicorn entry point for WorldOutLoud."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.api.router import router
from backend.core.exceptions import cloud_failure
from backend.core.http_policy import PrivateApiPolicy
from backend.core.lifespan import lifespan
from backend.repositories.supabase_repository import CloudError

app = FastAPI(
    title="WorldOutLoud",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(PrivateApiPolicy)
app.add_exception_handler(CloudError, cloud_failure)
app.include_router(router)

# Mount only the compiled dashboard after the HTTP and WebSocket API.
dashboard = Path(__file__).resolve().parents[1] / "dist"
if dashboard.is_dir():
    app.mount("/", StaticFiles(directory=dashboard, html=True), name="dashboard")
