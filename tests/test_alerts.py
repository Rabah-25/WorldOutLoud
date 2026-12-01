from backend.services.assistant.alerts import Alerts


def batch(sequence, label="chair", confidence=0.9):
    return {
        "sequence": sequence,
        "objects": [{"label": label, "confidence": confidence, "distance_m": None}],
    }


def test_alert_confirmation_duplicates_cooldowns_and_language():
    alerts = Alerts()
    assert alerts.observe(batch(1), 1, enabled=True) is None
    assert alerts.observe(batch(1), 1.1, enabled=True) is None
    assert alerts.observe(batch(0), 1.2, enabled=True) is None
    event = alerts.observe(batch(2), 1.4, enabled=True)
    assert (
        event["text"] == "Chair detected in the camera view."
        and "distance" not in event
    )
    assert alerts.observe(batch(3), 2, enabled=True) is None
    assert alerts.observe(batch(4), 10, enabled=True) is None
    assert alerts.observe(batch(5), 10.5, enabled=True) is None
    assert alerts.observe(batch(6), 33, "fr", enabled=True) is None
    assert "chaise" in alerts.observe(batch(7), 33.5, "fr", enabled=True)["text"]


def test_alert_false_positive_stale_missing_disabled_busy_and_shutdown():
    alerts = Alerts()
    assert alerts.observe(batch(1, confidence=0.6), 1, enabled=True) is None
    assert alerts.observe(batch(2), 2, enabled=True) is None
    assert alerts.observe(None, 2.1, enabled=True) is None
    assert alerts.observe(batch(3), 2.2, enabled=True) is None
    assert alerts.observe(batch(4), 2.5, enabled=True, busy=True) is None
    assert alerts.observe(batch(5), 3, enabled=False) is None
    assert alerts.observe(batch(6), 3.2, enabled=True) is None
    alerts.reset()
    assert alerts.observe(batch(7), 4, enabled=True) is None
    assert alerts.observe(batch(8, "door"), 4.2, enabled=True) is None


def test_alert_endpoint_requires_auth_live_video_and_fresh_native_data(client):
    response = client.post("/api/alerts", json={"enabled": True})
    assert response.status_code == 401
    response = client.post(
        "/api/alerts",
        headers={"Authorization": "Bearer user-a"},
        json={"enabled": True},
    )
    assert response.status_code == 200 and response.json() == {"event": None}


def test_native_replay_cannot_refresh_old_detection_age():
    from test_quest_live import batch as native_batch

    from backend.schemas.quest import NativeBatch
    from backend.services.quest.context import NativeContext

    context = NativeContext()
    value = NativeBatch(**native_batch())
    assert context.update(value)
    context.received -= 1
    assert not context.update(value) and context.current() is None
