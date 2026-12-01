from fastapi import Depends, Header, HTTPException, Request

from backend.repositories.supabase_repository import (
    CloudError,
    Principal,
    SupabaseRepository,
)


def auth_service(application):
    service = getattr(application.state, "auth", None)
    if service is None:
        raise CloudError("SUPABASE_NOT_CONFIGURED")
    return service


async def authenticate(request: Request, authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Supabase sign-in required")
    return await auth_service(request.app).verify(authorization[7:])


def repository_for(application, user):
    service = auth_service(application)
    return SupabaseRepository(service.config, application.state.http, user)


def repository(request: Request, user: Principal = Depends(authenticate)):
    return repository_for(request.app, user)
