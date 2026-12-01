import hashlib
import json
from unittest.mock import AsyncMock

from conftest import USER_A, USER_B, application_routes
from fastapi.openapi.utils import get_openapi
from fastapi.testclient import TestClient

from backend.app import app
from backend.repositories.supabase_repository import Principal
from backend.runtime import user_state as runtime


def test_api_schema_matches_the_unified_architecture_baseline():
    # Captured from 84f7ea0. Generated locally with the HTTP schema endpoints disabled.
    schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
    canonical = json.dumps(schema, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(canonical).hexdigest() == (
        "613f09dba73e0763f3391a1651f343781c7b960c0fe9a9e5739abb285665f623"
    )


def test_route_methods_and_authentication_dependencies_match_the_baseline():
    registrations = {
        (method, route.path): tuple(
            dep.call.__name__ for dep in route.dependant.dependencies
        )
        for route in application_routes(app)
        if route.path.startswith("/api/")
        for method in (getattr(route, "methods", None) or {"WS"})
    }
    repository_routes = {
        ("POST", "/api/auth/logout"),
        ("GET", "/api/status"),
        ("POST", "/api/quest/telemetry"),
        ("GET", "/api/observations"),
        ("GET", "/api/sessions"),
        ("GET", "/api/questions"),
        ("GET", "/api/observations/{key}/image"),
        ("DELETE", "/api/observations/{key}"),
        ("POST", "/api/frame"),
        ("POST", "/api/rtc"),
        ("POST", "/api/ask"),
        ("POST", "/api/alerts"),
    }
    authenticate_routes = {
        ("POST", "/api/quest/observations"),
        ("GET", "/api/quest/observations"),
        ("GET", "/api/rtc/config"),
        ("DELETE", "/api/rtc/{peer_id}"),
    }
    assert registrations == {
        ("GET", "/api/config"): (),
        ("POST", "/api/auth/login"): (),
        ("POST", "/api/auth/refresh"): (),
        ("WS", "/api/live"): (),
        **dict.fromkeys(repository_routes, ("repository",)),
        **dict.fromkeys(authenticate_routes, ("authenticate",)),
    }
    assert not {route.path for route in application_routes(app)} & {
        "/docs",
        "/redoc",
        "/openapi.json",
    }


def test_lifespan_closes_the_shared_client_and_per_user_peers(cloud, monkeypatch):
    detector = object()
    monkeypatch.setattr(runtime.model_template, "model", detector)
    with TestClient(app):
        http = app.state.http
        assert app.state.auth.client is http
        owner = runtime.state_for(Principal(USER_A, "user-a"))
        other = runtime.state_for(Principal(USER_B, "user-b"))
        assert owner.vision.model is other.vision.model is detector
        assert owner.vision is not other.vision
        assert owner.relay is not other.relay
        assert owner.announcements is not other.announcements
        peer = AsyncMock()
        owner.peers.add(peer)
    peer.close.assert_awaited_once()
    assert http.is_closed
    assert not runtime.states
