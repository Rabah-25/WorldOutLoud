"""Derive sanitized measurements from matching real device/browser reports, never generate evidence."""

import argparse
import hashlib
import json
import statistics
from datetime import datetime
from pathlib import Path


def stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def measured(values):
    values = [x for x in values if isinstance(x, (int, float)) and x >= 0]
    return (
        {
            "min": round(min(values), 2),
            "median": round(statistics.median(values), 2),
            "max": round(max(values), 2),
            "samples": len(values),
        }
        if values
        else None
    )


def summarize(device, browser):
    rows = device["samples"]
    samples = browser["samples"]
    if not rows or not samples:
        raise ValueError("ACTUAL_SAMPLES_REQUIRED")
    if stamp(samples[-1]["utc"]) < stamp(rows[0]["observed_utc"]) or stamp(
        samples[0]["utc"]
    ) > stamp(rows[-1]["observed_utc"]):
        raise ValueError("REPORTS_DO_NOT_OVERLAP")
    fps = [
        (b["decoded"] - a["decoded"]) / (stamp(b["utc"]) - stamp(a["utc"]))
        for a, b in zip(samples, samples[1:])
        if b["decoded"] > a["decoded"] and stamp(b["utc"]) > stamp(a["utc"])
    ]
    starts = [x for x in device["operations"] if x["action"] == "start"]
    stops = [x for x in device["operations"] if x["action"] == "stop"]
    recovery = []
    for start in starts[1:]:
        boundary = next(
            (stamp(x["utc"]) for x in stops if stamp(x["utc"]) > stamp(start["utc"])),
            float("inf"),
        )
        window = [
            x for x in samples if stamp(start["utc"]) <= stamp(x["utc"]) < boundary
        ]
        resumed = next(
            (
                b
                for a, b in zip(window, window[1:])
                if b["width"] > 0 and b["decoded"] > a["decoded"]
            ),
            None,
        )
        recovery.append(
            {
                "start_utc": start["utc"],
                "actual_decode_resumed": resumed is not None,
                "seconds_start_to_observed_progress": round(
                    stamp(resumed["utc"]) - stamp(start["utc"]), 2
                )
                if resumed
                else None,
            }
        )

    def pipeline(section, key):
        return [x.get("pipeline", {}).get(section, {}).get(key) for x in rows]

    return {
        "scope": "real serial-targeted Quest and real authenticated Chromium; not synthetic RTP",
        "run_id": device["run_id"],
        "started_utc": rows[0]["observed_utc"],
        "ended_utc": rows[-1]["observed_utc"],
        "camera_fps": measured(
            [x.get("camera_fps") for x in rows if x.get("camera_fps", 0) > 0]
        ),
        "native_inference_counter": measured(
            [x.get("completed_inferences") for x in rows]
        ),
        "detected_object_count": measured([x.get("objects") for x in rows]),
        "valid_depth_count": measured([x.get("valid_depths") for x in rows]),
        "depth_accuracy": "NOT TESTED; no independently measured distance supplied",
        "transport_received_counter": measured(pipeline("transport", "received")),
        "transport_fps": measured(
            [x for x in pipeline("transport", "fps") if x is not None and x > 0]
        ),
        "backend_latest_rtp_age_ms": measured(pipeline("transport", "age_ms")),
        "saved_this_process_counter": measured(
            pipeline("storage", "saved_this_process")
        ),
        "storage_errors": measured(pipeline("storage", "errors")),
        "processing_errors": measured(pipeline("processing", "errors")),
        "viewer_decoded_fps": measured(fps),
        "viewer_dimensions": sorted(
            {f"{x['width']}x{x['height']}" for x in samples if x["width"]}
        ),
        "viewer_reported_drop_counter": measured([x.get("dropped") for x in samples]),
        "viewer_recovery": recovery,
        "navigation_preserved_video": browser.get("navigation_preserved_video"),
        "voice_output_callback_samples": measured(
            [x.get("speaker_samples_consumed") for x in rows]
        ),
        "voice_client_queue_ms": measured(
            [
                x.get("microphone_capture_to_send_ms")
                for x in rows
                if x.get("microphone_rate")
            ]
        ),
        "voice_callback_wait_ms": measured(
            [
                x.get("output_queue_to_callback_ms")
                for x in rows
                if x.get("microphone_rate")
            ]
        ),
        "playback_overflow_drops": measured(
            [x.get("dropped_playback_samples") for x in rows]
        ),
        "audible_quality": "NOT GRADED by this script; separate owner feedback is required",
        "glass_to_glass_latency": "NOT MEASURED; RTP age and decoder progress are separate metrics",
        "cross_network": "NOT TESTED; actual direct UDP candidates only",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("device", type=Path)
    parser.add_argument("browser", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = summarize(
        json.loads(args.device.read_text()), json.loads(args.browser.read_text())
    )
    result["source_report_sha256"] = {
        kind: hashlib.sha256(path.read_bytes()).hexdigest()
        for kind, path in [("device", args.device), ("browser", args.browser)]
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print("Sanitized real measurement summary:", args.output)


if __name__ == "__main__":
    main()
