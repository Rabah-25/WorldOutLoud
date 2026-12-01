"""Keep tunnel verification, real device and real browser runs in one supervised sequence."""

import argparse
import json
import os
import re
import secrets
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values

from scripts.https_readiness import registered_endpoint, wait_ready

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    credentials = dotenv_values(ROOT / ".env.hardware-test")
    ready = bool(
        credentials.get("WOL_HIL_EMAIL") and credentials.get("WOL_HIL_PASSWORD")
    )
    credentials.clear()
    if not args.prepare_only and not ready:
        raise SystemExit(
            "BLOCKED: populate the ignored restricted local credentials file; never send values in chat"
        )
    receipt = json.loads((ROOT / "tmp/live-endpoint.json").read_text())
    local = receipt.get("local_url", "http://127.0.0.1:8003")
    parsed = urlsplit(local)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.username
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise SystemExit("Loopback backend URL required")
    folder = ROOT / "tmp" / ("hil-live-" + secrets.token_hex(6))
    folder.mkdir()
    with httpx.Client(timeout=10, trust_env=False) as client:
        cfg = client.get(local.rstrip("/") + "/api/config")
        cfg.raise_for_status()
        cfg = cfg.json()
    pin = (ROOT / "supabase/.temp/project-ref").read_text().strip()
    if (
        cfg.get("backend_instance") != receipt.get("backend_instance")
        or cfg.get("deployment_environment") != "production"
        or cfg.get("supabase_project_ref") != pin
        or cfg.get("cleanup_configured")
    ):
        raise SystemExit("Existing production backend verification failed")
    log = (folder / "tunnel-private.log").open("wb")
    tunnel = subprocess.Popen(
        [
            str(ROOT / "tools/cloudflared/cloudflared.exe"),
            "tunnel",
            "--no-autoupdate",
            "--protocol",
            "http2",
            "--url",
            local,
        ],
        stdout=log,
        stderr=log,
    )
    try:
        endpoint = None
        for _ in range(90):
            endpoint = registered_endpoint((folder / "tunnel-private.log").read_bytes())
            if endpoint:
                break
            if tunnel.poll() is not None:
                raise RuntimeError("OWNED_TUNNEL_EXITED")
            time.sleep(0.5)
        if not endpoint:
            raise RuntimeError("NO_REGISTERED_TUNNEL")
        readiness = wait_ready(
            endpoint,
            cfg["backend_instance"],
            timeout=180,
            instance_field="backend_instance",
            expected_environment="production",
            expected_project_ref=pin,
        )
        receipt = json.loads((ROOT / "tmp/live-endpoint.json").read_text())
        receipt.update(
            https_url=endpoint,
            https=readiness,
            backend_instance=cfg["backend_instance"],
            state="SOFTWARE_READY_OWNER_LOGIN_PENDING",
            hil_tunnel_pid=tunnel.pid,
        )
        (ROOT / "tmp/live-endpoint.json").write_text(json.dumps(receipt, indent=2))
        print("VERIFIED current HTTPS:", endpoint, flush=True)
        from .publish_quest_endpoint import publish

        try:
            receipt["quest_discovery"] = publish(ROOT, receipt)
        except RuntimeError as error:
            receipt["quest_discovery"] = {"error": str(error)}
        (ROOT / "tmp/live-endpoint.json").write_text(json.dumps(receipt, indent=2))
        workers = []
        run_started = time.time()
        for module, name in (
            []
            if args.prepare_only
            else [
                ("scripts.hil_operate", "device"),
                ("scripts.hil_browser_start", "browser"),
            ]
        ):
            file = (folder / (name + "-private.log")).open("wb")
            process = subprocess.Popen(
                [str(ROOT / ".venv/Scripts/python.exe"), "-m", module]
                + (["--video-only"] if name == "device" else []),
                stdout=file,
                stderr=file,
            )
            file.close()
            workers.append((name, process))
        for name, process in workers:
            try:
                process.wait(timeout=190)
            except subprocess.TimeoutExpired:
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    capture_output=True,
                )
                print(
                    name,
                    "BLOCKED timeout; native session has its own 120s deadline",
                    flush=True,
                )
        browser = ROOT / "tmp/hil-browser-real-report.json"
        if workers and browser.exists() and browser.stat().st_mtime >= run_started:
            data = json.loads(browser.read_text())
            print(
                "Real browser result:",
                json.dumps(
                    {
                        k: data.get(k)
                        for k in (
                            "authentication",
                            "decoding",
                            "navigation_preserved_video",
                            "error",
                        )
                    }
                ),
                flush=True,
            )
        print(
            "HTTPS_PREPARED; no hardware test run"
            if args.prepare_only
            else "HIL_FINISHED; review real reports; backend remains running",
            flush=True,
        )
        failures = 0
        while not Path(receipt["stop_file"]).exists() and tunnel.poll() is None:
            time.sleep(20)
            try:
                with httpx.Client(timeout=5, trust_env=False) as client:
                    health = client.get(endpoint + "/api/config")
                    health.raise_for_status()
                    if health.json().get("backend_instance") != cfg["backend_instance"]:
                        raise RuntimeError("INSTANCE_CHANGED")
                failures = 0
                state = "SOFTWARE_READY_OWNER_LOGIN_PENDING"
            except Exception:
                failures += 1
                state = "BLOCKED_HTTPS_UNAVAILABLE"
            current = json.loads((ROOT / "tmp/live-endpoint.json").read_text())
            if current.get("https_url") == endpoint:
                current["state"] = state
                current["consecutive_https_failures"] = failures
                (ROOT / "tmp/live-endpoint.json").write_text(
                    json.dumps(current, indent=2)
                )
    finally:
        if "endpoint" in locals():
            current = json.loads((ROOT / "tmp/live-endpoint.json").read_text())
            if current.get("https_url") == endpoint:
                try:
                    from .publish_quest_endpoint import publish

                    publish(ROOT, clear=True)
                except RuntimeError:
                    pass
                current.update(
                    https_url=None,
                    hil_tunnel_pid=None,
                    state="LOCAL_ONLY_PUBLIC_TUNNEL_STOPPED",
                )
                (ROOT / "tmp/live-endpoint.json").write_text(
                    json.dumps(current, indent=2)
                )
        if tunnel.poll() is None:
            tunnel.terminate()
            tunnel.wait(timeout=15)
        log.close()


if __name__ == "__main__":
    main()
