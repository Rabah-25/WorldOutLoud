"""Observe owner-measured physical targets through read-only, app-scoped USB diagnostics."""

import argparse
import csv
import json
import math
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADB = Path(
    "C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK/platform-tools/adb.exe"
)
SERIAL = "340YC20G7L00MF"


def grade(objects, label, reference):
    matches = [
        x for x in objects if x.get("label") == label and x.get("confidence", 0) >= 0.45
    ]
    if len(matches) != 1:
        return {
            "status": "object_not_detected"
            if not matches
            else "ambiguous_multiple_targets",
            "estimated_m": None,
        }
    obj = matches[0]
    value = obj.get("range_m")
    status = obj.get("distance_status", "unknown")
    normal = obj.get("normal_confidence")
    if normal is not None and (
        not isinstance(normal, (float, int))
        or not math.isfinite(normal)
        or not 0.5 <= normal <= 1
    ):
        status = "depth_low_confidence"
    result = {
        "status": status,
        "estimated_m": None,
        "confidence": obj.get("confidence"),
        "normal_confidence": obj.get("normal_confidence"),
        "depth_association": obj.get("depth_association"),
    }
    if (
        status == "approximate_current_depth"
        and isinstance(value, (float, int))
        and math.isfinite(value)
        and 0.2 <= value <= 4
    ):
        error = abs(value - reference)
        result.update(
            estimated_m=value,
            absolute_error_m=error,
            relative_error_percent=100 * error / reference,
        )
    return result


def summary(rows):
    valid = [r for r in rows if r.get("estimated_m") is not None]
    return {
        "opportunities": len(rows),
        "successful_measurements": len(valid),
        "success_percent": 100 * len(valid) / len(rows) if rows else None,
        "mean_absolute_error_m": statistics.mean(x["absolute_error_m"] for x in valid)
        if valid
        else None,
        "median_absolute_error_m": statistics.median(
            x["absolute_error_m"] for x in valid
        )
        if valid
        else None,
        "mean_relative_error_percent": statistics.mean(
            x["relative_error_percent"] for x in valid
        )
        if valid
        else None,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--object", required=True, choices=["chair", "bottle", "laptop", "book"]
    )
    p.add_argument("--distance", required=True, type=float)
    p.add_argument("--owner-measurement-confirmed", required=True, action="store_true")
    p.add_argument(
        "--condition",
        choices=["stationary", "gentle_head_motion"],
        default="stationary",
    )
    p.add_argument("--seconds", type=int, default=8)
    p.add_argument("--trials", type=int, default=3)
    args = p.parse_args()
    if (
        not 0.2 <= args.distance <= 4
        or not 3 <= args.seconds <= 30
        or not 1 <= args.trials <= 5
    ):
        p.error("reference .2..4m; seconds 3..30; trials 1..5")
    (ROOT / "quest/STOCK_DEVICE_POLICY.md").read_text()
    folder = (
        ROOT
        / "tmp"
        / ("depth-trial-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
    )
    folder.mkdir()

    def adb(*command):
        return subprocess.run(
            [str(ADB), "-s", SERIAL, *command],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout

    if (
        adb("get-state").strip() != "device"
        or adb("shell", "getprop", "ro.product.model").strip() != "Quest 3S"
    ):
        raise RuntimeError("VERIFIED_QUEST_REQUIRED")
    before = time.time()
    device = float(adb("shell", "date", "-u", "+%s").strip())
    after = time.time()
    offset = device + 0.5 - (before + after) / 2
    uncertainty = 0.5 + (after - before) / 2
    rows = []
    seen = set()
    report = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "object": args.object,
        "actual_m": args.distance,
        "reference": "owner-confirmed tape/ruler distance from front camera to visible target surface",
        "condition": args.condition,
        "trial_method": "consecutive time windows at one owner-measured placement; no claim of independent repositioning",
        "device_minus_host_seconds": offset,
        "clock_modified": False,
        "rows": rows,
    }
    for trial in range(1, args.trials + 1):
        for _ in range(args.seconds):
            row = {
                "trial": trial,
                "sampled_utc": datetime.now(timezone.utc).isoformat(),
                "status": "diagnostic_unavailable",
                "estimated_m": None,
            }
            try:
                adb(
                    "pull",
                    "/sdcard/Android/data/org.worldoutloud.quest/files/diagnostics.json",
                    str(folder / "device-private.json"),
                )
                d = json.loads(
                    (folder / "device-private.json").read_text(encoding="utf-8-sig")
                )
                stamp = d["timestamp"]
                age = (
                    time.time()
                    + offset
                    - datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
                )
                if stamp in seen:
                    row["status"] = "duplicate_diagnostic"
                elif not -uncertainty <= age < 3 + uncertainty:
                    row["status"] = "stale_diagnostic"
                elif not d.get("active") or not d.get("tracking"):
                    row["status"] = "camera_inactive_or_untracked"
                else:
                    seen.add(stamp)
                    row.update(
                        grade(
                            d.get("detected_objects") or [], args.object, args.distance
                        )
                    )
                    row.update(
                        {
                            key: d.get(key)
                            for key in (
                                "timestamp",
                                "completed_inferences",
                                "inference_ms",
                                "camera_fps",
                                "inference_fps",
                                "depth_motion_metres",
                                "depth_motion_degrees",
                                "depth_ray_attempts",
                                "projection_error_pixels",
                                "depth_reprojected",
                                "overlay_world",
                                "overlay_fallback",
                            )
                        }
                    )
            except (subprocess.SubprocessError, ValueError, KeyError) as error:
                row["error_type"] = type(error).__name__
            rows.append(row)
            time.sleep(1)
    report.update(
        ended_utc=datetime.now(timezone.utc).isoformat(),
        statistics=summary(rows),
        status="MEASURED; judge accuracy and coverage separately",
    )
    target = ROOT / "evidence/depth"
    target.mkdir(exist_ok=True)
    name = (
        "quest-"
        + args.object
        + "-"
        + str(args.distance)
        + "m-"
        + args.condition
        + "-"
        + folder.name.removeprefix("depth-trial-")
    )
    (target / (name + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    with (target / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
        fields = sorted(set(k for row in rows for k in row))
        writer = csv.DictWriter(f, fieldnames=["actual_m", "object", *fields])
        writer.writeheader()
        writer.writerows(
            {"actual_m": args.distance, "object": args.object, **row} for row in rows
        )
    print(json.dumps(report["statistics"]))


if __name__ == "__main__":
    main()
