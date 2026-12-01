from fastapi.responses import JSONResponse


async def cloud_failure(request, error):
    return JSONResponse(
        status_code=error.status,
        content={"detail": error.code, "save_confirmed": False},
        headers={"Cache-Control": "no-store"},
    )
