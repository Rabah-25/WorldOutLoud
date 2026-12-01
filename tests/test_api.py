import cv2
import numpy as np
import pytest
from conftest import HEADERS
from starlette.websockets import WebSocketDisconnect

from backend.runtime import user_state as runtime


def test_deployment_label_is_explicit_and_contains_no_credentials(client, monkeypatch):
    monkeypatch.setenv("WORLDOUTLOUD_ENVIRONMENT", "disposable")
    config = client.get("/api/config").json()
    assert config["deployment_environment"] == "disposable"
    assert not any(
        "key" in key or "token" in key or "password" in key for key in config
    )
    monkeypatch.setenv("WORLDOUTLOUD_ENVIRONMENT", "unexpected")
    assert client.get("/api/config").json()["deployment_environment"] == "unverified"


def test_read_only_preview_allows_signin_and_reads_but_blocks_writes(
    client, monkeypatch
):
    monkeypatch.setenv("WORLDOUTLOUD_READ_ONLY", "true")
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "a@example.test", "password": "valid-password"},
        ).status_code
        == 200
    )
    assert client.get("/api/status", headers=HEADERS).status_code == 200
    assert client.get("/api/observations", headers=HEADERS).status_code == 200
    assert client.get("/api/config").json()["read_only"] is True
    for path in ("/api/frame", "/api/ask", "/api/rtc", "/api/quest/observations"):
        response = client.post(path, headers=HEADERS, json={})
        assert (
            response.status_code == 403
            and response.json()["detail"] == "READ_ONLY_ENVIRONMENT"
        )
    assert (
        client.delete(
            "/api/observations/11111111-1111-4111-8111-111111111111", headers=HEADERS
        ).status_code
        == 403
    )
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/api/live"):
            pass
    assert error.value.code == 4403


def test_authenticated_stun_config_and_local_only_option(client, monkeypatch):
    assert client.get("/api/rtc/config").status_code == 401
    monkeypatch.setenv("WEBRTC_STUN_URL", "stun:stun.cloudflare.com:3478")
    assert client.get("/api/rtc/config", headers=HEADERS).json() == {
        "iceServers": [{"urls": ["stun:stun.cloudflare.com:3478"]}]
    }
    monkeypatch.setenv("WEBRTC_STUN_URL", "")
    assert client.get("/api/rtc/config", headers=HEADERS).json() == {"iceServers": []}
    monkeypatch.setenv("WEBRTC_STUN_URL", "turn:paid.example.test")
    assert client.get("/api/rtc/config", headers=HEADERS).status_code == 503


def test_no_public_debug_schema(client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404
    for path in ("/.env", "/backend/app.py", "/api/unknown"):
        assert client.get(path).status_code == 404


def test_rtc_without_video_is_rejected(client):
    response = client.post(
        "/api/rtc",
        headers=HEADERS,
        json={
            "sdp": "v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\n",
            "type": "offer",
            "role": "publish",
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid WebRTC video offer"


def test_auth_and_evidence_flow(client, cloud, monkeypatch):
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)
    assert client.get("/api/status").status_code == 401
    assert (
        client.get(
            "/api/status", headers={"Authorization": "Bearer invented-secret"}
        ).status_code
        == 401
    )
    assert (
        client.get("/api/status", headers=HEADERS).json()["search_mode"]
        == "postgres_full_text"
    )
    assert (
        client.post("/api/frame", content=b"invalid", headers=HEADERS).status_code
        == 422
    )
    picture = np.random.default_rng(20).integers(0, 255, (128, 128, 3), np.uint8)
    jpg = cv2.imencode(".jpg", picture)[1].tobytes()
    result = client.post("/api/frame", content=jpg, headers=HEADERS)
    assert result.status_code == 200 and result.json()["saved"] == 1
    rows = client.get("/api/observations", headers=HEADERS).json()
    key = rows[0]["id"]
    assert client.get("/api/observations?q=", headers=HEADERS).status_code == 200
    assert (
        client.get(
            "/api/observations", headers={"Authorization": "Bearer user-b"}
        ).json()
        == []
    )
    assert client.get("/api/observations/" + key + "/image").status_code == 401
    assert (
        client.get("/api/observations/" + key + "/image", headers=HEADERS).status_code
        == 200
    )
    assert (
        client.get(
            "/api/observations/" + key + "/image",
            headers={"Authorization": "Bearer user-b"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/ask", headers=HEADERS, json={"question": "hello", "language": "ar"}
        ).status_code
        == 422
    )
    result = client.post(
        "/api/ask",
        headers=HEADERS,
        json={"question": "What is here?", "language": "fr", "scope": "memory"},
    ).json()
    assert "pas assez" in result["answer"] and result["history_saved"]
    assert result["evidence"] == [key]
    assert len(client.get("/api/questions", headers=HEADERS).json()) == 1
    assert (
        client.get("/api/questions", headers={"Authorization": "Bearer user-b"}).json()
        == []
    )
    deleted = client.delete("/api/observations/" + key, headers=HEADERS)
    assert deleted.status_code == 202 and deleted.json()["status"] == "deleting"
    assert (
        client.get("/api/observations/" + key + "/image", headers=HEADERS).status_code
        == 404
    )


def test_login_refresh_logout(client):
    assert (
        client.post(
            "/api/auth/login", json={"email": "a@example.test", "password": "bad"}
        ).status_code
        == 401
    )
    signed_in = client.post(
        "/api/auth/login",
        json={"email": "a@example.test", "password": "valid-password"},
    )
    assert (
        signed_in.status_code == 200
        and signed_in.headers["cache-control"] == "no-store"
    )
    assert (
        client.post(
            "/api/auth/refresh", json={"refresh_token": "refresh-a"}
        ).status_code
        == 200
    )
    assert client.post("/api/auth/logout", headers=HEADERS).status_code == 200


def test_cloud_errors_never_report_a_save(client, cloud, monkeypatch):
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)
    cloud.fail("storage-POST", 429)
    picture = np.random.default_rng(29).integers(0, 255, (128, 128, 3), np.uint8)
    jpg = cv2.imencode(".jpg", picture)[1].tobytes()
    result = client.post("/api/frame", content=jpg, headers=HEADERS)
    assert result.status_code == 429 and result.json()["save_confirmed"] is False
    assert client.get("/api/status", headers=HEADERS).json()["metrics"]["saved"] == 0
    cloud.fail("search_observations", 503)
    assert client.get("/api/observations", headers=HEADERS).status_code == 503


def test_missing_configuration_is_explicit(client, monkeypatch):
    import backend.app as application

    monkeypatch.setattr(application.app.state, "auth", None)
    assert client.get("/api/config").json()["supabase_configured"] is False
    response = client.get("/api/observations", headers=HEADERS)
    assert (
        response.status_code == 503
        and response.json()["detail"] == "SUPABASE_NOT_CONFIGURED"
    )


def test_current_questions_use_fresh_ram_evidence_without_archiving_every_frame(
    client, cloud, monkeypatch
):
    import time
    from datetime import datetime, timezone

    from conftest import USER_A

    import backend.app as application
    from backend.repositories.supabase_repository import Principal

    state = runtime.state_for(Principal(USER_A, "user-a"))
    state.live = object()
    state.latest_frame = np.zeros((100, 100, 3), np.uint8)
    state.latest_received = time.monotonic()
    state.latest_timestamp = datetime.now(timezone.utc).isoformat()
    monkeypatch.setattr(
        state.vision, "describe", lambda image: (b"jpeg", "CURRENT SIGN", [], 100)
    )
    response = client.post(
        "/api/ask",
        headers=HEADERS,
        json={"question": "Read the sign", "scope": "current"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "Recognized text: CURRENT SIGN"
    assert data["current_frame_timestamp"] and data["evidence"] == [] and not cloud.rows
    state.latest_received -= 3
    data = client.post(
        "/api/ask",
        headers=HEADERS,
        json={"question": "Read the sign", "scope": "current"},
    ).json()
    assert (
        data["current_frame_timestamp"] is None and "CURRENT SIGN" not in data["answer"]
    )


def test_authenticated_memory_and_errors_are_not_browser_cached(client):
    for path, headers in [
        ("/api/config", {}),
        ("/api/observations", HEADERS),
        ("/api/questions", HEADERS),
        ("/api/status", {}),
    ]:
        result = client.get(path, headers=headers)
        assert result.headers["cache-control"] == "no-store"
        assert result.headers["x-content-type-options"] == "nosniff"


def test_optional_turn_is_authenticated_and_requires_verified_free_access(
    client, monkeypatch
):
    monkeypatch.setenv("WEBRTC_TURN_URL", "turns:relay.example.test:443?transport=tcp")
    monkeypatch.setenv("WEBRTC_TURN_USERNAME", "fixture-user")
    monkeypatch.setenv("WEBRTC_TURN_CREDENTIAL", "fixture-secret")
    monkeypatch.delenv("WEBRTC_TURN_FREE_CONFIRMED", raising=False)
    assert client.get("/api/rtc/config", headers=HEADERS).status_code == 503
    monkeypatch.setenv("WEBRTC_TURN_FREE_CONFIRMED", "true")
    assert client.get("/api/rtc/config").status_code == 401
    relay = client.get("/api/rtc/config", headers=HEADERS).json()["iceServers"][-1]
    assert relay == {
        "urls": ["turns:relay.example.test:443?transport=tcp"],
        "username": "fixture-user",
        "credential": "fixture-secret",
    }
    monkeypatch.setenv(
        "WEBRTC_TURN_URL", "turns:user:password@relay.example.test:443/path"
    )
    assert client.get("/api/rtc/config", headers=HEADERS).status_code == 503
