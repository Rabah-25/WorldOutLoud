"""A startup command must not replace an existing verified production process."""

import json

import httpx
import pytest

from scripts import start_live


def test_reuse_requires_exact_recorded_backend_and_project(tmp_path, monkeypatch):
    folder = tmp_path / "tmp"
    folder.mkdir()
    receipt = {"local_url": "http://127.0.0.1:8004", "backend_instance": "recorded"}
    (folder / "live-endpoint.json").write_text(json.dumps(receipt))
    actual = {
        "backend_instance": "recorded",
        "deployment_environment": "production",
        "supabase_project_ref": "pinned",
        "supabase_configured": True,
        "semantic_search": True,
        "read_only": False,
        "cleanup_configured": False,
    }

    def route(request):
        if request.url.path == "/api/config":
            return httpx.Response(200, json=actual)
        if request.url.path == "/":
            return httpx.Response(200, text="WorldOutLoud")
        return httpx.Response(401)

    real = httpx.Client
    monkeypatch.setattr(
        start_live.httpx,
        "Client",
        lambda **kwargs: real(transport=httpx.MockTransport(route)),
    )
    assert start_live.reusable_backend(tmp_path, 8004, "pinned") == receipt
    actual["backend_instance"] = "other-process"
    with pytest.raises(RuntimeError, match="IDENTITY_MISMATCH"):
        start_live.reusable_backend(tmp_path, 8004, "pinned")
    actual["backend_instance"] = "recorded"
    actual["supabase_project_ref"] = "other-project"
    with pytest.raises(RuntimeError, match="IDENTITY_MISMATCH"):
        start_live.reusable_backend(tmp_path, 8004, "pinned")
