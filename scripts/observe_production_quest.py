"""Bounded normal-APK observation: read-only serial-targeted diagnostics, no HIL bridge."""

import argparse
import hashlib
import json
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from scripts.quest_production_config import DISCOVERY, PROJECT, production_account

ROOT = Path(__file__).resolve().parents[1]
ADB = Path(
    "C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK/platform-tools/adb.exe"
)
SERIAL = "340YC20G7L00MF"


def public_report(report):
    value = json.loads(json.dumps(report))
    for row in value.get("samples", []):
        latest = row.get("pipeline", {}).get("storage", {}).get("latest")
        if isinstance(latest, dict):
            latest.pop("id", None)
    value["sanitization"] = (
        "Observation identifiers removed; numeric/timing/health fields retained. No images, tokens or speech content."
    )
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=int, default=90)
    args = parser.parse_args()
    if not 10 <= args.duration <= 300:
        parser.error("duration must be 10..300 seconds")
    (ROOT / "quest/STOCK_DEVICE_POLICY.md").read_text()
    folder = (
        ROOT
        / "tmp"
        / (
            "production-observer-"
            + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        )
    )
    folder.mkdir()
    run = lambda *cmd: (
        subprocess.run(
            [str(ADB), "-s", SERIAL, *cmd],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout
    )
    if (
        run("get-state").strip() != "device"
        or run("shell", "getprop", "ro.product.model").strip() != "Quest 3S"
    ):
        raise RuntimeError("VERIFIED_QUEST_REQUIRED")
    before = time.time()
    device_epoch = float(run("shell", "date", "-u", "+%s").strip())
    after = time.time()
    clock_offset = device_epoch + 0.5 - (before + after) / 2
    clock_uncertainty = 0.5 + (after - before) / 2
    endpoint = json.loads((ROOT / "tmp/live-endpoint.json").read_text())
    account = production_account(ROOT)
    grant = None
    report = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "actual normal production APK; no HIL bridge, injected grant or synthetic video",
        "serial": SERIAL,
        "project_ref": PROJECT,
        "samples": [],
        "diagnostic_errors": [],
    }
    report.update(
        device_minus_host_seconds=round(clock_offset, 3),
        clock_uncertainty_seconds=round(clock_uncertainty, 3),
        clock_modified=False,
    )
    origin = DISCOVERY.split("/api/")[0]
    with httpx.Client(timeout=15, trust_env=False) as client:
        try:
            cfg = client.get(origin + "/api/config")
            cfg.raise_for_status()
            cfg = cfg.json()
            if (
                cfg.get("backend_instance") != endpoint["backend_instance"]
                or cfg.get("supabase_project_ref") != PROJECT
            ):
                raise RuntimeError("PRODUCTION_IDENTITY_MISMATCH")
            login = client.post(
                origin + "/api/auth/login",
                json={k: account[k] for k in ("email", "password")},
            )
            account.clear()
            login.raise_for_status()
            grant = login.json()
            headers = {"Authorization": "Bearer " + grant["access_token"]}
            start = time.monotonic()
            while time.monotonic() - start < args.duration:
                try:
                    run(
                        "pull",
                        "/sdcard/Android/data/org.worldoutloud.quest/files/diagnostics.json",
                        str(folder / "device-private.json"),
                    )
                    d = json.loads(
                        (folder / "device-private.json").read_text(encoding="utf-8-sig")
                    )
                    age = (
                        datetime.now(timezone.utc)
                        - datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
                    ).total_seconds() + clock_offset
                    if not -clock_uncertainty <= age < 15 + clock_uncertainty:
                        raise RuntimeError("STALE_DEVICE_DIAGNOSTIC")
                    status = client.get(origin + "/api/status", headers=headers)
                    status.raise_for_status()
                    status = status.json()
                    if status.get("backend_instance") != endpoint["backend_instance"]:
                        raise RuntimeError("BACKEND_INSTANCE_CHANGED")
                    row = {
                        k: d.get(k)
                        for k in (
                            "timestamp",
                            "session_status",
                            "production_mode",
                            "authenticated",
                            "active",
                            "tracking",
                            "camera_ready",
                            "copied_frames",
                            "camera_fps",
                            "render_fps",
                            "completed_inferences",
                            "inference_ms",
                            "inference_fps",
                            "maximum_confidence",
                            "objects",
                            "valid_depths",
                            "nearest_depth_m",
                            "depth_status",
                            "depth_query_ms",
                            "depth_ray_attempts",
                            "stream_status",
                            "backend_host",
                            "last_error",
                            "speaker_samples_consumed",
                            "dropped_playback_samples",
                        )
                    }
                    row.update(
                        utc=datetime.now(timezone.utc).isoformat(),
                        pipeline=status["pipeline"],
                        publisher_state=status["publisher_state"],
                        stream=status["stream"],
                    )
                    # Object class/score/surface distance only; no images, text, user IDs or tokens.
                    row["native_objects"] = [
                        {
                            k: o.get(k)
                            for k in (
                                "label",
                                "confidence",
                                "distance_m",
                                "distance_status",
                            )
                        }
                        for o in (status.get("quest_observation") or {}).get(
                            "objects", []
                        )
                    ]
                    report["samples"].append(row)
                except (
                    RuntimeError,
                    httpx.HTTPError,
                    subprocess.SubprocessError,
                ) as error:
                    report["diagnostic_errors"].append(
                        {
                            "kind": type(error).__name__,
                            "code": str(error)
                            if isinstance(error, RuntimeError)
                            else None,
                        }
                    )
                time.sleep(2)
        finally:
            account.clear()
            if grant:
                report["observer_logout_http"] = client.post(
                    origin + "/api/auth/logout",
                    headers={"Authorization": "Bearer " + grant["access_token"]},
                ).status_code
                grant.clear()
    report["ended_utc"] = datetime.now(timezone.utc).isoformat()
    rows = report["samples"]
    report["automatic_production_authentication"] = any(
        r.get("production_mode") and r.get("authenticated") for r in rows
    )
    report["actual_rtp_received"] = any(
        r["stream"] and r["pipeline"]["transport"]["received"] > 0 for r in rows
    )
    report["camera_fps_median"] = (
        statistics.median([r["camera_fps"] for r in rows if r.get("camera_ready")])
        if any(r.get("camera_ready") for r in rows)
        else None
    )
    report["depth_accuracy"] = "NOT TESTED; no measured reference distance supplied"
    report["status"] = "MEASURED" if rows else "BLOCKED"
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    public = public_report(report)
    public["private_source_sha256"] = hashlib.sha256(
        (folder / "report.json").read_bytes()
    ).hexdigest()
    (
        ROOT
        / (
            "evidence/test-results/normal-production-device-"
            + folder.name.removeprefix("production-observer-")
            + ".json"
        )
    ).write_text(json.dumps(public, indent=2) + "\n")
    (
        ROOT / "evidence/test-results/normal-production-device-measurements.json"
    ).write_text(json.dumps(public, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "status",
                    "automatic_production_authentication",
                    "actual_rtp_received",
                    "camera_fps_median",
                    "depth_accuracy",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
