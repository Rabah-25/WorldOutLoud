"""HTTP policy without wrapping receive(), so aborted voice turns remain observable."""

import os

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse


class PrivateApiPolicy:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or not path.startswith("/api/"):
            await self.app(scope, receive, send)
            return
        auth_paths = ("/api/auth/login", "/api/auth/refresh", "/api/auth/logout")
        if (
            os.getenv("WORLDOUTLOUD_READ_ONLY") == "true"
            and scope["method"] not in ("GET", "HEAD", "OPTIONS")
            and path not in auth_paths
        ):
            response = JSONResponse(
                status_code=403,
                content={"detail": "READ_ONLY_ENVIRONMENT"},
                headers={
                    "Cache-Control": "no-store",
                    "X-Content-Type-Options": "nosniff",
                },
            )
            await response(scope, receive, send)
            return

        async def protected_send(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
            await send(message)

        await self.app(scope, receive, protected_send)
