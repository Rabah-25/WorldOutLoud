import httpx
import pytest

from scripts.start_demo import monitor


def test_monitor_reports_real_freshness_and_logs_out_without_printing_credentials(
    monkeypatch, capsys
):
    calls = []

    def handle(r):
        calls.append(r.url.path)
        if r.url.path.endswith("login"):
            return httpx.Response(
                200, json={"access_token": "private-token", "expires_in": 60}
            )
        if r.url.path.endswith("status"):
            return httpx.Response(
                200,
                json={
                    "stream": True,
                    "frame_age_ms": 100,
                    "publisher_state": "connected",
                    "metrics": {"received": 12},
                },
            )
        return httpx.Response(200, json={})

    client = httpx.Client(transport=httpx.MockTransport(handle))
    monkeypatch.setattr("scripts.start_demo.httpx.Client", lambda **k: client)

    class Child:
        def poll(self):
            return None

    monitor(
        "http://127.0.0.1:8002",
        {
            "SUPABASE_TEST_EMAIL_A": "private-email",
            "SUPABASE_TEST_PASSWORD_A": "private-password",
        },
        Child(),
        once=True,
    )
    output = capsys.readouterr().out
    assert (
        "fresh received media" in output
        and "received=12" in output
        and "private-" not in output
    )
    assert calls[-1] == "/api/auth/logout"


def test_monitor_auth_failure_never_reports_a_live_stream(monkeypatch, capsys):
    client = httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(401, json={"detail": "private password"})
        )
    )
    monkeypatch.setattr("scripts.start_demo.httpx.Client", lambda **k: client)

    class Child:
        def poll(self):
            return None

    with pytest.raises(SystemExit, match="AUTHENTICATED_STATUS"):
        monitor(
            "http://127.0.0.1:8002",
            {"SUPABASE_TEST_EMAIL_A": "x", "SUPABASE_TEST_PASSWORD_A": "x"},
            Child(),
            once=True,
        )
    output = capsys.readouterr().out
    assert (
        "HTTP 401" in output
        and "private password" not in output
        and "fresh received media" not in output
    )
