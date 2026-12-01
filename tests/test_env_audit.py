import json
from pathlib import Path

from scripts.env_audit import MODELS, audit


def files(root):
    value = "\n".join(key + "=" + val for key, val in MODELS.items()) + "\n"
    (root / ".env").write_text(value + "GEMINI_API_KEY=private-fixture-not-real\n")
    (root / ".env.example").write_text(value)


def test_actual_private_env_and_templates_are_checked_without_values(tmp_path):
    files(tmp_path)
    report = audit(tmp_path, overrides=[])
    assert (
        report["ok"]
        and report["actual_private_env_inspected"]
        and ".env.gemini" in report["optional_or_required_absent"]
    )
    assert (
        "private-fixture-not-real" not in json.dumps(report)
        and not report["values_reported"]
    )


def test_obsolete_fields_and_persistent_overrides_are_reported_not_modified(tmp_path):
    files(tmp_path)
    path = tmp_path / ".env"
    path.write_text(
        path.read_text()
        + "ALLOW_LOCAL_SPEECH=true\nVOSK_MODEL_EN=private-model-location\n"
    )
    before = path.read_bytes()
    report = audit(tmp_path, overrides=[{"scope": "User", "name": "PIPER_EXECUTABLE"}])
    assert not report["ok"] and report["files"][0]["obsolete_fields"] == [
        "ALLOW_LOCAL_SPEECH",
        "VOSK_MODEL_EN",
    ]
    assert path.read_bytes() == before and "private-model-location" not in json.dumps(
        report
    )


def test_model_override_mismatch_is_not_silently_replaced(tmp_path):
    files(tmp_path)
    path = tmp_path / ".env.gemini"
    path.write_text(
        "GEMINI_VISION_MODEL=unapproved-model\nGEMINI_LIVE_MODEL="
        + MODELS["GEMINI_LIVE_MODEL"]
        + "\n"
    )
    report = audit(tmp_path, overrides=[])
    assert not report["ok"]
    assert any(
        "GEMINI_VISION_MODEL" in row["model_fields_not_matching"]
        for row in report["files"]
    )
    from scripts.check_config import demo_gemini

    assert demo_gemini(tmp_path)["GEMINI_VISION_MODEL"] == "unapproved-model"
