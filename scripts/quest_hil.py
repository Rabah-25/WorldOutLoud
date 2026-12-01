"""Real-device evidence collector. No generated frames, passwords or privileged operations."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "org.worldoutloud.quest"
SDK = Path(
    "C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK"
)


def utc():
    return datetime.now(timezone.utc).isoformat()


def camera_result(samples):
    fresh = []
    for d in samples:
        try:
            age = (
                datetime.now(timezone.utc)
                - datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
            ).total_seconds()
        except (KeyError, ValueError, TypeError):
            continue
        if 0 <= age < 15:
            fresh.append(d)
    counts = [d.get("copied_frames", 0) for d in fresh]
    passed = (
        len(counts) > 1
        and max(counts) > min(counts)
        and any(d.get("camera_ready") and d.get("active") for d in fresh)
    )
    return {
        "status": "PHYSICAL TEST PASS" if passed else "BLOCKED",
        "fresh_samples": len(fresh),
        "frame_delta": max(counts) - min(counts) if counts else 0,
        "scope": "actual device capture counters only; not labels, depth accuracy or visual quality",
    }


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--serial", default="340YC20G7L00MF")
    a.add_argument("--seconds", type=int, default=60)
    a.add_argument("--update", action="store_true")
    a.add_argument("--no-backend", action="store_true")
    args = a.parse_args()
    if not 10 <= args.seconds <= 300:
        raise SystemExit("Duration must be 10..300 seconds")
    os.chdir(ROOT)
    (ROOT / "quest/STOCK_DEVICE_POLICY.md").read_text()
    folder = (
        ROOT
        / "tmp"
        / ("quest-hil-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
    )
    folder.mkdir(parents=True)
    report = {
        "started_utc": utc(),
        "serial": args.serial,
        "checks": {},
        "operations": [],
        "system_changes": False,
        "images_shared": False,
    }
    samples = []
    launcher = None
    endpoint = None
    original = None

    def check(name, status, **details):
        report["checks"][name] = {"status": status, **details}
        print(name + ": " + status, flush=True)

    def run(cmd):
        r = subprocess.run(
            [str(x) for x in cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=35,
        )
        if r.returncode:
            raise RuntimeError("COMMAND_FAILED_" + Path(str(cmd[0])).name)
        return r.stdout

    def adb(*cmd):
        report["operations"].append(["adb", "-s", args.serial, *cmd[:4]])
        return run([SDK / "platform-tools/adb.exe", "-s", args.serial, *cmd])

    try:
        devices = run([SDK / "platform-tools/adb.exe", "devices", "-l"])
        line = next(
            (
                x
                for x in devices.splitlines()
                if x.startswith(args.serial + " ") or x.startswith(args.serial + "\t")
            ),
            "",
        )
        if not re.search(r"^" + re.escape(args.serial) + r"\s+device\b", line):
            check(
                "usb",
                "BLOCKED",
                action="Accept normal USB authorization dialog"
                if "unauthorized" in line
                else "Connect/power on the already authorized Quest using USB; do not change settings",
            )
            return
        model = adb("shell", "getprop", "ro.product.model").strip()
        if model != "Quest 3S":
            raise RuntimeError("UNEXPECTED_DEVICE_MODEL")
        check("usb", "AUTOMATED PASS", model=model)
        paths = adb("shell", "pm", "path", PACKAGE).splitlines()
        base = next(
            (
                x[8:]
                for x in paths
                if x.startswith("package:") and x.endswith("/base.apk")
            ),
            None,
        )
        if not base:
            raise RuntimeError("WORLDOUTLOUD_NOT_INSTALLED")
        installed = folder / "installed.apk"
        adb("pull", base, str(installed))
        build = SDK / "build-tools/36.0.0"
        java = SDK.parent / "OpenJDK"
        os.environ["JAVA_HOME"] = str(java)

        def signer(p):
            out = run([build / "apksigner.bat", "verify", "--print-certs", p])
            return re.search(r"certificate SHA-256 digest: ([0-9a-f]+)", out).group(1)

        receipt = json.loads(
            (ROOT / "evidence/test-results/release-quest-apk.json").read_text()
        )
        apk = ROOT / receipt["apk"]
        sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        if sha(apk) != receipt["sha256"]:
            raise RuntimeError("RELEASE_HASH_MISMATCH")
        from scripts.build_quest_release import validate_package

        badging = run([build / "aapt.exe", "dump", "badging", apk])
        validate_package(badging)
        cert = signer(apk)
        if cert != receipt["certificate_sha256"] or cert != signer(installed):
            raise RuntimeError("SIGNER_MISMATCH")
        permissions = run([build / "aapt.exe", "dump", "permissions", apk])
        (folder / "permissions.txt").write_text(permissions)
        # Permission changes require explicit review, never auto-grant.
        allowed = {
            "android.permission.INTERNET",
            "android.permission.ACCESS_NETWORK_STATE",
            "android.permission.RECORD_AUDIO",
            "android.permission.MODIFY_AUDIO_SETTINGS",
            "android.permission.BLUETOOTH",
            "android.permission.BLUETOOTH_ADMIN",
            "horizonos.permission.HEADSET_CAMERA",
            "com.oculus.permission.USE_SCENE",
            "com.oculus.permission.USE_ANCHOR_API",
            "org.worldoutloud.quest.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION",
        }
        declared = set(re.findall(r"uses-permission: name='([^']+)'", permissions))
        if declared - allowed:
            raise RuntimeError("PERMISSION_REVIEW_REQUIRED")
        check(
            "apk",
            "AUTOMATED PASS",
            sha256=receipt["sha256"],
            certificate_sha256=cert,
            version=re.search(r"versionName='([^']+)'", badging).group(1),
            permissions=sorted(declared),
        )
        if sha(installed) != sha(apk):
            if not args.update:
                check(
                    "installed_revision",
                    "BLOCKED",
                    action="Verified release differs. Re-run with -Update after permission review.",
                )
                return
            out = adb("install", "-r", str(apk))
            if "Success" not in out:
                raise RuntimeError("UPDATE_FAILED")
            adb("pull", base, str(folder / "updated.apk"))
            if sha(folder / "updated.apk") != sha(apk):
                raise RuntimeError("INSTALLED_HASH_MISMATCH")
        check("installed_revision", "AUTOMATED PASS")
        if not args.no_backend:
            start = time.time()
            log = (folder / "launcher-private.log").open("wb")
            launcher = subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-File",
                    "scripts/start-worldoutloud-live.ps1",
                ],
                stdout=log,
                stderr=log,
            )
            log.close()
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                if launcher.poll() is not None:
                    break
                ep = ROOT / "tmp/live-endpoint.json"
                if ep.exists() and ep.stat().st_mtime >= start:
                    endpoint = json.loads(ep.read_text())
                    break
                time.sleep(1)
            if endpoint is None:
                check(
                    "backend",
                    "BLOCKED",
                    action="Inspect private launcher log; expired Gemini eligibility, memory, port or network gate must be resolved legitimately",
                )
            else:
                with httpx.Client(timeout=12, trust_env=False) as client:
                    cfg = client.get(endpoint["https_url"] + "/api/config")
                    cfg.raise_for_status()
                    cfg = cfg.json()
                if (
                    cfg.get("backend_instance") != endpoint["backend_instance"]
                    or cfg.get("supabase_project_ref")
                    != endpoint["supabase_project_ref"]
                ):
                    raise RuntimeError("ENDPOINT_IDENTITY_MISMATCH")
                check(
                    "backend",
                    "AUTOMATED PASS",
                    url=endpoint["https_url"],
                    project=endpoint["supabase_project_ref"],
                )
                remote = "/sdcard/Android/data/" + PACKAGE + "/files/session.json"
                adb("pull", remote, str(folder / "original-session.json"))
                original = json.loads(
                    (folder / "original-session.json").read_text(encoding="utf-8-sig")
                )
                config = {
                    **original,
                    "server_url": endpoint["https_url"],
                    "allow_cloud_images": False,
                }
                p = folder / "test-session.json"
                p.write_text(json.dumps(config))
                adb("shell", "am", "force-stop", PACKAGE)
                adb("push", str(p), remote)
        adb(
            "shell",
            "am",
            "start",
            "-n",
            PACKAGE + "/com.unity3d.player.UnityPlayerGameActivity",
        )
        check(
            "launch", "AUTOMATED PASS", scope="Intent launch; camera remains unverified"
        )
        print(
            "Wear Quest. For local capture press A. For online select right stick, X and native login. Accept only normal app dialogs. Look at a nonpersonal chair/sign. No automatic image consent.",
            flush=True,
        )
        end = time.monotonic() + args.seconds
        crashes = 0
        running = 0
        while time.monotonic() < end:
            try:
                pid = adb("shell", "pidof", PACKAGE).strip()
            except RuntimeError:
                pid = ""
            if pid:
                running += 1
                # Do not persist arbitrary log text: it may contain personal speech.
                log = adb("logcat", "--pid=" + pid, "-d", "-t", "150", "-v", "brief")
                crashes += len(re.findall(r"FATAL EXCEPTION|Fatal signal", log))
            try:
                adb(
                    "pull",
                    "/sdcard/Android/data/" + PACKAGE + "/files/diagnostics.json",
                    str(folder / "diag-private.json"),
                )
                d = json.loads(
                    (folder / "diag-private.json").read_text(encoding="utf-8-sig")
                )
                keys = (
                    "timestamp",
                    "active",
                    "camera_ready",
                    "camera_permission",
                    "scene_permission",
                    "microphone_permission",
                    "copied_frames",
                    "camera_fps",
                    "render_fps",
                    "completed_inferences",
                    "inference_ms",
                    "inference_fps",
                    "detections_received",
                    "objects",
                    "valid_depths",
                    "nearest_depth_m",
                    "microphone_queue_chunks",
                    "microphone_dropped_chunks",
                    "speaker_samples_consumed",
                    "speaker_queue_samples",
                )
                samples.append({k: d[k] for k in keys if k in d})
                if endpoint and "Cannot resolve" in d.get("backend_status", ""):
                    check("quest_https", "FAILED", error="DNS_FAILURE")
                elif endpoint and "HTTP 200" in d.get("backend_status", ""):
                    check(
                        "quest_https",
                        "PHYSICAL TEST PASS",
                        scope="app-reported HTTPS config only",
                    )
            except (RuntimeError, ValueError):
                pass
            time.sleep(2)
        report["samples"] = samples
        report["checks"]["camera"] = camera_result(samples)
        if endpoint:
            metrics = Path(endpoint["stop_file"]).parent / "metrics-private.jsonl"
            rows = (
                [json.loads(line) for line in metrics.read_text().splitlines()]
                if metrics.exists()
                else []
            )
            # Metrics producer contains only anonymous counters, never owner UUIDs or transcripts.
            report["backend_measurements"] = rows[-150:]
            received = [
                owner.get("received", 0)
                for row in rows
                for owner in row.get("owners", [])
            ]
            check(
                "backend_rtp",
                "PHYSICAL TEST PASS" if received and max(received) > 0 else "BLOCKED",
                scope="real backend counters; same-owner pairing and viewer decoding require separate browser evidence",
            )
        check(
            "lifecycle",
            "FAILED" if crashes else "AUTOMATED PASS" if running else "BLOCKED",
            running_samples=running,
            fatal_log_markers=crashes,
        )
        for name in (
            "labels_accuracy",
            "depth_accuracy",
            "ocr",
            "gemini_actual_image",
            "english_french_conversation",
            "audible_playback",
            "interruption_quality",
            "production_dashboard_login",
            "dashboard_decoded_frames",
            "cross_network_ice",
        ):
            check(
                name,
                "NOT TESTED",
                reason="Requires authenticated active session and physical or browser evidence; no fixtures used",
            )
    except Exception as e:
        check(
            "runner",
            "FAILED",
            error=str(e) if isinstance(e, RuntimeError) else type(e).__name__,
        )
    finally:
        if original is not None:
            # Restore owner configuration, with test cloud-image consent never retained.
            original["allow_cloud_images"] = False
            p = folder / "restore-session.json"
            p.write_text(json.dumps(original))
            adb("shell", "am", "force-stop", PACKAGE)
            adb(
                "push",
                str(p),
                "/sdcard/Android/data/" + PACKAGE + "/files/session.json",
            )
        if endpoint:
            Path(endpoint["stop_file"]).touch()
        if launcher:
            try:
                launcher.wait(timeout=30)
            except subprocess.TimeoutExpired:
                report["shutdown"] = (
                    "BLOCKED: owned launcher has not exited; inspect before terminating"
                )
        report["finished_utc"] = utc()
        (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print("Report: " + str(folder / "report.json"), flush=True)
        if any(c["status"] == "FAILED" for c in report["checks"].values()):
            raise SystemExit(1)
        if any(c["status"] == "BLOCKED" for c in report["checks"].values()):
            raise SystemExit(2)


if __name__ == "__main__":
    main()
