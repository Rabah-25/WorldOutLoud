from datetime import datetime, timedelta, timezone

from scripts.quest_hil import camera_result


def sample(count, age=0, active=True):
    return {
        "timestamp": (datetime.now(timezone.utc) - timedelta(seconds=age)).isoformat(),
        "copied_frames": count,
        "active": active,
        "camera_ready": active,
    }


def test_launch_or_old_counts_never_establish_capture():
    assert camera_result([])["status"] == "BLOCKED"
    assert camera_result([sample(10), sample(10)])["status"] == "BLOCKED"
    assert camera_result([sample(1, 90), sample(30, 80)])["status"] == "BLOCKED"
    assert (
        camera_result([sample(1, active=False), sample(30, active=False)])["status"]
        == "BLOCKED"
    )


def test_only_fresh_increasing_device_counts_establish_counter_evidence():
    result = camera_result([sample(2), sample(7)])
    assert result["status"] == "PHYSICAL TEST PASS" and result["frame_delta"] == 5
    assert "not labels" in result["scope"]
