"""Backend lifecycle contract with mocked Supabase; not physical camera evidence."""

from conftest import USER_A

from backend.runtime import user_state as runtime


def test_ended_voice_metrics_do_not_report_an_active_conversation(client):
    headers = {"Authorization": "Bearer user-a"}
    assert client.get("/api/status", headers=headers).status_code == 200
    state = runtime.states[USER_A]
    state.voice_metrics = {"images_sent": 5, "audio_windows_reserved": 2}
    state.voice_active = False
    value = client.get("/api/status", headers=headers).json()
    assert value["pipeline"]["voice"]["images_sent"] == 5
    assert value["pipeline"]["voice"]["active"] is False
    state.voice_active = True
    assert (
        client.get("/api/status", headers=headers).json()["pipeline"]["voice"]["active"]
        is True
    )
