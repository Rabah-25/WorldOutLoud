import json
import subprocess

import pytest

from scripts.quest_production_config import (
    DISCOVERY,
    PROJECT,
    production_account,
    run_editor,
)


def setup(root, monkeypatch):
    monkeypatch.setattr(
        subprocess, "run", lambda *a, **k: type("Result", (), {"returncode": 0})()
    )
    (root / ".env").write_text("SUPABASE_URL=https://" + PROJECT + ".supabase.co\n")
    (root / ".env.quest-production").write_text(
        'WOL_PRODUCTION_EMAIL=fixture@example.test\nWOL_PRODUCTION_PASSWORD="fixture @ # special"\n'
    )


def test_local_build_account_is_explicit_project_pinned_and_has_no_admin_key(
    tmp_path, monkeypatch
):
    setup(tmp_path, monkeypatch)
    value = production_account(tmp_path)
    assert set(value) == {"email", "password", "project_ref", "discovery_url"}
    assert (
        value["password"] == "fixture @ # special"
        and value["discovery_url"] == DISCOVERY
    )
    (tmp_path / ".env").write_text("SUPABASE_URL=https://other.supabase.co\n")
    with pytest.raises(ValueError, match="PROJECT_MISMATCH"):
        production_account(tmp_path)


def test_missing_or_unignored_account_never_falls_back_to_hil(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    (tmp_path / ".env.quest-production").unlink()
    with pytest.raises(ValueError, match="POPULATE"):
        production_account(tmp_path)
    monkeypatch.setattr(
        subprocess, "run", lambda *a, **k: type("Result", (), {"returncode": 1})()
    )
    with pytest.raises(ValueError, match="GIT_IGNORED"):
        production_account(tmp_path)


def test_failed_build_removes_only_its_temporary_account_asset(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    asset = tmp_path / "quest/WorldOutLoud/Assets/Resources/WorldOutLoudProduction.json"

    def command(args, **kwargs):
        if args[0] == "git":
            return type("Result", (), {"returncode": 0})()
        config = json.loads(asset.read_text())
        assert config["project_ref"] == PROJECT
        assert set(config) == {"project_ref", "discovery_url", "account_sha256"}
        assert len(config["account_sha256"]) == 64
        assert "fixture" not in asset.read_text()
        raise subprocess.TimeoutExpired("Unity", 1200)

    monkeypatch.setattr(subprocess, "run", command)
    with pytest.raises(subprocess.TimeoutExpired):
        run_editor(["Unity"], {}, tmp_path, False)
    assert not asset.exists()


def test_hil_build_never_packages_the_production_account(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    result, account = run_editor(["Unity"], {}, tmp_path, True)
    assert account is None and result.returncode == 0
    assert not (
        tmp_path / "quest/WorldOutLoud/Assets/Resources/WorldOutLoudProduction.json"
    ).exists()
