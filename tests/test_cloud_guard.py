from pathlib import Path

import pytest
from tests_target_guard import disposable_config


def test_cloud_write_guard_rejects_production_project(monkeypatch):
    monkeypatch.setenv("DISPOSABLE_AUTHORIZED", "true")
    monkeypatch.setenv("SUPABASE_TEST_PROJECT_REF", "protected-project")
    monkeypatch.setenv("SUPABASE_URL", "https://protected-project.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "test-public")
    monkeypatch.setattr(Path, "read_text", lambda *args, **kwargs: "protected-project")
    with pytest.raises(RuntimeError, match="separate disposable project"):
        disposable_config()


def test_cloud_write_guard_rejects_unapproved_or_mismatched_project(monkeypatch):
    monkeypatch.setenv("DISPOSABLE_AUTHORIZED", "false")
    monkeypatch.setenv("SUPABASE_TEST_PROJECT_REF", "test-project")
    monkeypatch.setenv("SUPABASE_URL", "https://test-project.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "test-public")
    monkeypatch.setattr(Path, "read_text", lambda *args, **kwargs: "protected-project")
    with pytest.raises(RuntimeError, match="separate disposable project"):
        disposable_config()
    monkeypatch.setenv("DISPOSABLE_AUTHORIZED", "true")
    monkeypatch.setenv("SUPABASE_URL", "https://other-project.supabase.co")
    with pytest.raises(RuntimeError, match="separate disposable project"):
        disposable_config()
