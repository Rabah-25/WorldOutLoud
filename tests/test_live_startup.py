import json

import httpx
import pytest

from scripts.https_readiness import wait_ready
from scripts.start_live import child_environment, production_settings, public_ready

PIN = "abcdefghijklmnopqrst"


def files(root):
    (root / "supabase/.temp").mkdir(parents=True)
    (root / "supabase/.temp/project-ref").write_text(PIN)
    (root / ".env").write_text(
        "SUPABASE_URL=https://"
        + PIN
        + ".supabase.co\nSUPABASE_PUBLISHABLE_KEY=sb_publishable_fixture\nSUPABASE_SECRET_KEY=sb_secret_fixture\n"
    )
    (root / ".env.disposable").write_text("SUPABASE_URL=https://wrong.supabase.co\n")


def test_live_startup_only_loads_pinned_production_env_and_strips_admin_access(
    tmp_path,
):
    files(tmp_path)
    config, pin = production_settings(tmp_path)
    assert pin == PIN
    env = child_environment(tmp_path, config, pin, "owner-instance")
    assert env["SUPABASE_URL"] == "https://" + PIN + ".supabase.co"
    assert env["SUPABASE_SECRET_KEY"] == env["SUPABASE_SERVICE_ROLE_KEY"] == ""
    assert (
        env["CLEANUP_ENABLED"] == "false"
        and env["WORLDOUTLOUD_ENVIRONMENT"] == "production"
    )
    assert (
        env["PYTHON_DOTENV_DISABLED"] == "1"
        and env["WOL_BACKEND_INSTANCE"] == "owner-instance"
    )
    (tmp_path / ".env").write_text(
        (tmp_path / ".env").read_text().replace(PIN, "otherprojectxxxxxxxxx")
    )
    with pytest.raises(RuntimeError, match="PRODUCTION_PROJECT_MISMATCH"):
        production_settings(tmp_path)


def test_live_startup_has_no_disposable_fallback(tmp_path):
    files(tmp_path)
    (tmp_path / ".env").unlink()
    with pytest.raises(RuntimeError, match="PRODUCTION_PROJECT_MISMATCH"):
        production_settings(tmp_path)


@pytest.mark.parametrize(
    "field,value",
    [
        ("deployment_environment", "disposable"),
        ("supabase_project_ref", "other"),
        ("backend_instance", "old"),
    ],
)
def test_live_readiness_rejects_wrong_environment_project_or_process(field, value):
    config = {
        "backend_instance": "own",
        "deployment_environment": "production",
        "supabase_project_ref": PIN,
        "supabase_configured": True,
        "semantic_search": True,
        "read_only": False,
        "cleanup_configured": False,
    }
    config[field] = value
    with httpx.Client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=config))
    ) as client:
        with pytest.raises(RuntimeError, match="LIVE_BACKEND_IDENTITY_MISMATCH"):
            public_ready("http://127.0.0.1:8003", "own", PIN, client)


def test_production_https_requires_identity_and_anonymous_denial():
    config = {
        "backend_instance": "own",
        "deployment_environment": "production",
        "supabase_project_ref": PIN,
    }

    def handler(request):
        if request.url.path == "/api/config":
            return httpx.Response(200, json=config)
        if request.url.path == "/api/status":
            return httpx.Response(401)
        return httpx.Response(200, text="WorldOutLoud")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert (
            wait_ready(
                "https://fixture.test",
                "own",
                client=client,
                resolver=lambda *a, **k: [],
                instance_field="backend_instance",
                expected_environment="production",
                expected_project_ref=PIN,
            )["status"]
            == "PASS"
        )
        config["supabase_project_ref"] = "wrong"
        with pytest.raises(RuntimeError, match="PROJECT_MISMATCH"):
            wait_ready(
                "https://fixture.test",
                "own",
                timeout=0.001,
                pause=lambda _: None,
                client=client,
                resolver=lambda *a, **k: [],
                instance_field="backend_instance",
                expected_environment="production",
                expected_project_ref=PIN,
            )


def test_runtime_reports_resource_and_provider_blockers_together(monkeypatch):
    from scripts import start_live

    monkeypatch.setattr(start_live, "available_memory_gib", lambda: 2.5)
    monkeypatch.setattr(
        start_live,
        "eligibility",
        lambda *args: {
            "available": False,
            "error": "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED",
        },
    )
    report = start_live.runtime_gates({})
    assert len(report["blockers"]) == 3 and report["minimum_ram_gib"] == 3
    assert report["gemini"]["live"]["available"] is False


def test_healthy_backend_reuse_does_not_require_ram_for_a_second_engine_instance(
    monkeypatch,
):
    from scripts import start_live

    monkeypatch.setattr(start_live, "available_memory_gib", lambda: 2.5)
    monkeypatch.setattr(
        start_live, "eligibility", lambda *args: {"available": True, "error": None}
    )
    assert start_live.runtime_gates({}, new_engines=False)["blockers"] == []
    assert start_live.runtime_gates({})["blockers"] == ["LIVE_FREE_RAM_BELOW_3GIB"]


def test_launcher_releases_heavy_preflight_libraries_in_a_separate_process(
    tmp_path, monkeypatch
):
    from scripts import start_live

    calls = []

    def invoke(command, **kwargs):
        calls.append(command)
        return type(
            "Result",
            (),
            {"returncode": 0, "stdout": '[{"name":"FACE_MODEL","status":"PASS"}]'},
        )()

    monkeypatch.setattr(start_live.subprocess, "run", invoke)
    assert start_live.config_check(tmp_path)[0]["status"] == "PASS"
    assert calls[0][1:3] == ["-m", "scripts.check_config"]


def test_discovery_transport_failure_is_recoverable(monkeypatch, tmp_path):
    from scripts import publish_quest_endpoint

    def offline(*args):
        raise httpx.ReadTimeout("fixture timeout")

    monkeypatch.setattr(publish_quest_endpoint, "_publish", offline)
    with pytest.raises(RuntimeError, match="CLOUDFLARE_DISCOVERY_TRANSIENT_FAILURE"):
        publish_quest_endpoint.publish(tmp_path)
