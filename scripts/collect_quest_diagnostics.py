"""Read only WorldOutLoud numeric diagnostics from an explicitly targeted stock Quest."""

import argparse
import json
import math
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

NUMBERS = (
    "copied_frames",
    "camera_fps",
    "render_fps",
    "completed_inferences",
    "inference_fps",
    "inference_ms",
    "maximum_confidence",
    "detections_received",
    "valid_depths",
    "nearest_depth_m",
)
FLAGS = (
    "active",
    "camera_ready",
    "tracking",
    "camera_permission",
    "scene_permission",
    "microphone_permission",
    "speaker_playing",
    "online",
)


def sanitized_sample(data, device_time, max_age=10):
    try:
        stamp = datetime.fromisoformat(str(data["timestamp"]).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError()
        age = device_time - stamp.timestamp()
    except (KeyError, ValueError, TypeError):
        return {"fresh": False, "reason": "INVALID_TIMESTAMP"}
    safe = {
        "timestamp": stamp.isoformat(),
        "age_seconds": round(age, 2),
        "fresh": -2 <= age <= max_age,
        "error_present": bool(data.get("last_error")),
    }
    safe.update(
        {
            k: data[k]
            for k in NUMBERS
            if isinstance(data.get(k), (int, float))
            and not isinstance(data[k], bool)
            and math.isfinite(data[k])
        }
    )
    safe.update({k: data[k] for k in FLAGS if isinstance(data.get(k), bool)})
    return safe


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--serial", default="340YC20G7L00MF")
    parser.add_argument(
        "--output", type=Path, default=Path("tmp/quest-readonly-diagnostics.json")
    )
    parser.add_argument(
        "--adb",
        default="C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK/platform-tools/adb.exe",
    )
    args = parser.parse_args()
    report = {
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "status": "BLOCKED",
        "device_writes": False,
        "install_performed": False,
        "commands": [],
        "samples": [],
    }

    def adb(*parts, allow_missing=False):
        report["commands"].append("adb -s <AUTHORIZED_SERIAL> " + " ".join(parts))
        result = subprocess.run(
            [args.adb, "-s", args.serial, *parts],
            capture_output=True,
            text=True,
            timeout=12,
        )
        if result.returncode and allow_missing and not result.stderr.strip():
            return ""
        if result.returncode:
            raise RuntimeError(
                "UNAUTHORIZED"
                if "unauthorized" in result.stderr
                else "TARGET_UNAVAILABLE"
            )
        return result.stdout.strip()

    try:
        if adb("get-state") != "device":
            raise RuntimeError("TARGET_UNAVAILABLE")
        if adb("shell", "getprop", "ro.product.model") != "Quest 3S":
            raise RuntimeError("UNEXPECTED_DEVICE")
        report["package_present"] = adb(
            "shell", "pm", "path", "org.worldoutloud.quest"
        ).startswith("package:")
        report["app_running"] = bool(
            adb("shell", "pidof", "org.worldoutloud.quest", allow_missing=True)
        )
        for index in range(2):
            raw = adb(
                "shell",
                "cat",
                "/sdcard/Android/data/org.worldoutloud.quest/files/diagnostics.json",
            )
            device_time = float(adb("shell", "date", "+%s"))
            report["samples"].append(sanitized_sample(json.loads(raw), device_time))
            if index == 0:
                time.sleep(2)
        a, b = report["samples"]
        report["fresh_camera_counter_advanced"] = bool(
            a["fresh"]
            and b["fresh"]
            and b.get("camera_ready")
            and b.get("copied_frames", 0) > a.get("copied_frames", 0)
        )
        report["status"] = (
            "PASS" if all(s["fresh"] for s in report["samples"]) else "NOT-RUN"
        )
        report["scope"] = (
            "Read-only diagnostic freshness, not final APK camera/labels/depth/audio acceptance"
        )
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        report["reason"] = (
            str(error) if isinstance(error, RuntimeError) else type(error).__name__
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
