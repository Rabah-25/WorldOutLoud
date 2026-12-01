from scripts.collect_quest_diagnostics import sanitized_sample


def test_stale_and_invalid_quest_diagnostics_never_prove_capture():
    row = {
        "timestamp": "2026-11-21T12:00:00+00:00",
        "camera_fps": 24,
        "copied_frames": 1000,
    }
    assert not sanitized_sample(row, 1795263000)["fresh"]
    assert (
        sanitized_sample({"timestamp": "2026-11-21T12:00:00"}, 0)["reason"]
        == "INVALID_TIMESTAMP"
    )


def test_fresh_quest_metrics_drop_secrets_status_labels_and_nonfinite_values():
    from datetime import datetime, timezone

    row = {
        "timestamp": "2026-11-21T12:00:00Z",
        "camera_fps": 24,
        "copied_frames": 1000,
        "active": True,
        "status": "PRIVATE PASSWORD",
        "labels": ["private"],
        "error_stack": "private",
        "last_error": "private",
        "inference_ms": float("nan"),
    }
    safe = sanitized_sample(
        row, datetime(2026, 11, 21, 12, 0, 2, tzinfo=timezone.utc).timestamp()
    )
    assert safe["fresh"] and safe["camera_fps"] == 24 and safe["error_present"]
    assert (
        "private" not in str(safe).lower()
        and "inference_ms" not in safe
        and "status" not in safe
    )
