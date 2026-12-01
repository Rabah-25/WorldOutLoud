import pytest

from backend.services.assistant import question as question_service
from scripts.network_config import report


def test_hotspot_ip_changes_and_virtual_adapters_never_become_gateway():
    for address in ["192.168.137.1", "10.42.0.1"]:
        rows = [
            {"alias": "Wi-Fi", "ipv4": ["10.0.0.2"], "gateway": ["10.0.0.1"]},
            {
                "description": "Microsoft Wi-Fi Direct Virtual Adapter",
                "ipv4": [address],
            },
            {"description": "VMware Ethernet", "ipv4": ["192.168.6.1"]},
        ]
        r = report(rows)
        assert r["hotspot_addresses"] == [address]
        assert [i["kind"] for i in r["interfaces"]] == ["uplink", "hotspot", "virtual"]
    assert not report(
        [{"description": "Wi-Fi Direct", "ipv4": ["169.254.4.2", "127.0.0.1", "::1"]}]
    )["hotspot_addresses"]
    assert not report([])["hotspot_addresses"]
    assert (
        report(
            [{"description": "Ethernet", "ipv4": ["169.254.1.2"], "gateway": [None]}]
        )["interfaces"][0]["kind"]
        == "lan"
    )


@pytest.mark.parametrize(
    "since,until",
    [
        ("2026-01-01T00:00", "2026-02-01T00:00Z"),
        ("2026-03-01T00:00Z", "2026-02-01T00:00Z"),
    ],
)
def test_time_filters_reject_ambiguous_or_reversed_bounds(client, since, until):
    assert (
        client.get(
            "/api/observations",
            params={"since": since, "until": until},
            headers={"Authorization": "Bearer user-a"},
        ).status_code
        == 422
    )


def test_configuration_missing_values_are_named_not_exposed(tmp_path):
    from scripts.check_config import check

    (tmp_path / ".env").write_text(
        "SUPABASE_URL=http://invalid\nSUPABASE_PUBLISHABLE_KEY=not-a-private-fixture\n"
    )
    results = check(tmp_path)
    assert any(r["name"] == "SUPABASE_URL" and r["status"] == "FAIL" for r in results)
    assert "not-a-private-fixture" not in str(results)


def test_privacy_failure_blocks_persistence_and_private_images(
    monkeypatch, client, cloud
):
    import cv2
    import numpy as np
    from conftest import USER_A

    from backend.services.vision import privacy

    monkeypatch.setattr(
        privacy,
        "detector",
        lambda: (_ for _ in ()).throw(ValueError("FACE_MODEL_UNAVAILABLE")),
    )
    image = cv2.imencode(
        ".jpg", np.random.default_rng(8).integers(0, 255, (120, 160, 3), np.uint8)
    )[1].tobytes()
    response = client.post(
        "/api/frame",
        headers={"Authorization": "Bearer user-a", "Content-Type": "image/jpeg"},
        content=image,
    )
    assert response.status_code == 503 and not cloud.images
    key = "33333333-3333-4333-8333-333333333333"
    cloud.images[USER_A + "/" + key + ".jpg"] = image
    cloud.rows[key] = {
        "id": key,
        "user_id": USER_A,
        "status": "ready",
        "image_path": USER_A + "/" + key + ".jpg",
    }
    private = client.get(
        "/api/observations/" + key + "/image",
        headers={"Authorization": "Bearer user-a"},
    )
    assert (
        private.status_code == 503
        and private.json()["detail"] == "PRIVACY_PROCESSING_FAILED"
    )


def test_session_followups_and_last_seen_never_cross_session(client, cloud):
    import asyncio
    from datetime import datetime, timezone

    from conftest import USER_A, USER_B

    from backend.app import app
    from backend.repositories.supabase_repository import Principal
    from backend.runtime.user_state import state_for

    sid = "44444444-4444-4444-8444-444444444444"
    other = "55555555-5555-4555-8555-555555555555"
    cloud.sessions[sid] = USER_A
    cloud.sessions[other] = USER_A
    for key, session, label in [("chair", sid, "chair"), ("bag", other, "backpack")]:
        cloud.rows[key] = {
            "id": key,
            "user_id": USER_A,
            "session_id": session,
            "status": "ready",
            "text": "",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "objects": [{"label": label, "confidence": 0.9}],
            "info": "",
        }
    headers = {"Authorization": "Bearer user-a"}
    first = client.post(
        "/api/ask",
        headers=headers,
        json={"question": "Did we see a chair earlier?", "session_id": sid},
    ).json()
    assert first["evidence"] == ["chair"] and "chair" in first["answer"]
    follow = client.post(
        "/api/ask",
        headers=headers,
        json={"question": "Where was it last seen?", "session_id": sid},
    ).json()
    assert (
        follow["evidence"] == ["chair"]
        and "real-world location is not known" in follow["answer"]
    )
    absent = client.post(
        "/api/ask",
        headers=headers,
        json={"question": "Where was it last seen?", "session_id": other},
    ).json()
    assert "chair" not in absent["evidence"]
    isolated = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-b"},
        json={"question": "Did we see a chair earlier?", "session_id": sid},
    ).json()
    assert isolated["evidence"] == []


def test_live_revalidates_token_during_session(monkeypatch, client, cloud, gemini_free):
    import asyncio
    import json

    import backend.services.assistant.live as live

    class Provider:
        def __init__(self):
            self.events = asyncio.Queue()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        def __aiter__(self):
            return self

        async def __anext__(self):
            return json.dumps(await self.events.get())

        async def send(self, value):
            if "setup" in json.loads(value):
                await self.events.put({"setupComplete": {}})

    for name, value in {
        "ALLOW_GEMINI_LIVE": "true",
        "FREE_TIER_CONFIRMED": "true",
        "GEMINI_LIVE_MODEL": "contract-model",
        "GEMINI_API_KEY": "fixture-only",
    }.items():
        monkeypatch.setenv(name, value)
    gemini_free()
    monkeypatch.setattr(live, "AUTH_RECHECK_SECONDS", 0.01)
    monkeypatch.setattr(live.websockets, "connect", lambda *a, **k: Provider())
    with client.websocket_connect("/api/live") as ws:
        ws.send_json({"token": "user-a", "language": "en"})
        assert ws.receive_json()["ready"]
        cloud.fail("user", 401)
        assert ws.receive_json()["error"] == "AUTH_INVALID"
    assert not live.active


def test_native_dnn_worker_cancellation_cannot_overlap_shared_network(
    tmp_path, monkeypatch
):
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor

    import numpy as np

    from backend.services.vision.detection import OnnxDetector

    class Net:
        active = 0
        peak = 0

        def setInput(self, _):
            self.active += 1
            self.peak = max(self.peak, self.active)
            time.sleep(0.02)

        def forward(self):
            time.sleep(0.02)
            self.active -= 1
            return np.zeros((1, 84, 8400), np.float32)

    net = Net()
    monkeypatch.setattr("cv2.dnn.readNetFromONNX", lambda _: net)
    labels = tmp_path / "labels.txt"
    labels.write_text("\n".join("class" + str(i) for i in range(80)))
    model = OnnxDetector("fixture", labels)
    with ThreadPoolExecutor(2) as pool:
        assert (
            list(pool.map(model.detect, [np.zeros((32, 32, 3), np.uint8)] * 4))
            == [[]] * 4
        )
    assert net.peak == 1


def test_admin_cleanup_key_cannot_be_normal_auth_configuration(monkeypatch):
    from backend.repositories.supabase_repository import CloudError, Config

    monkeypatch.setenv("SUPABASE_URL", "https://fixture.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_secret_never_use_here")
    with pytest.raises(CloudError):
        Config.environment()
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_fixture_long_enough")
    for url in (
        "https://:private@example.test",
        "https://example.test/path",
        "https://example.test?q=private",
    ):
        monkeypatch.setenv("SUPABASE_URL", url)
        with pytest.raises(CloudError):
            Config.environment()


def test_validated_faces_at_both_edges_are_present_in_encoded_output(monkeypatch):
    import cv2
    import numpy as np

    from backend.services.vision import privacy

    class Faces:
        count = 0

        def detect(self, scan):
            self.count += 1
            if self.count != 1:
                return None, None
            rows = []
            scale = 320 / 90
            top = (320 - round(80 * scale)) // 2
            for x, y, w, h in [(5, 5, 20, 20), (65, 5, 20, 20)]:
                points = [
                    (x + 0.25 * w, y + 0.3 * h),
                    (x + 0.75 * w, y + 0.3 * h),
                    (x + 0.5 * w, y + 0.5 * h),
                    (x + 0.3 * w, y + 0.75 * h),
                    (x + 0.7 * w, y + 0.75 * h),
                ]
                rows.append(
                    [
                        x * scale,
                        top + y * scale,
                        w * scale,
                        h * scale,
                        *[
                            v
                            for px, py in points
                            for v in (px * scale, top + py * scale)
                        ],
                        0.99,
                    ]
                )
            return None, np.array(rows, dtype=np.float32)

    monkeypatch.setattr(privacy, "detector", lambda: faces)
    faces = Faces()
    raw = cv2.imencode(
        ".jpg", np.random.default_rng(6).integers(0, 255, (80, 90, 3), np.uint8)
    )[1].tobytes()
    decoded = cv2.imdecode(np.frombuffer(privacy.protected_jpeg(raw), np.uint8), 1)
    assert abs(decoded[12:19, 12:19].astype(float) - 96).max() < 12
    assert abs(decoded[12:19, 72:79].astype(float) - 96).max() < 12
    assert decoded[40:50, 40:50].std() > 10


def test_gemini_privacy_preparation_failure_keeps_local_answer_and_sends_no_image(
    client, cloud, monkeypatch, gemini_free
):
    from unittest.mock import AsyncMock

    import cv2
    import numpy as np
    from conftest import USER_A

    from backend import app as application

    sid = "44444444-4444-4444-8444-444444444444"
    key = "33333333-3333-4333-8333-333333333333"
    cloud.sessions[sid] = USER_A
    cloud.rows[key] = {
        "id": key,
        "user_id": USER_A,
        "session_id": sid,
        "status": "ready",
        "timestamp": "2026-11-21T12:00:00Z",
        "text": "EXIT ROOM 204",
        "objects": [],
        "info": "",
    }
    cloud.rows[key]["image_path"] = USER_A + "/" + key + ".jpg"
    cloud.images[USER_A + "/" + key + ".jpg"] = cv2.imencode(
        ".jpg", np.zeros((100, 100, 3), np.uint8)
    )[1].tobytes()
    for name, value in {
        "GEMINI_API_KEY": "fake-unit-key",
        "GEMINI_VISION_MODEL": "fake-unit-model",
        "ALLOW_CLOUD_IMAGES": "true",
        "FREE_TIER_CONFIRMED": "true",
    }.items():
        monkeypatch.setenv(name, value)
    gemini_free()
    monkeypatch.setattr(
        question_service,
        "protected_jpeg",
        lambda _: (_ for _ in ()).throw(ValueError("FACE_MODEL_UNAVAILABLE")),
    )
    post = AsyncMock()
    monkeypatch.setattr(application.app.state.http, "post", post)
    response = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-a"},
        json={
            "question": "Read the sign",
            "session_id": sid,
            "allow_cloud_images": True,
        },
    )
    assert (
        response.status_code == 200 and response.json()["provider"] == "evidence-only"
    )
    assert (
        response.json()["provider_error"] == "PRIVACY_PROCESSING_FAILED"
        and "204" in response.json()["answer"]
    )
    post.assert_not_awaited()
