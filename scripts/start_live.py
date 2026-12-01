"""Production-account laptop backend; never reads disposable credentials.
Foreground ownership: Ctrl+C terminates only this launcher's backend/tunnel.
"""

import argparse
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values

from backend.services.assistant.gemini_policy import eligibility
from scripts.https_readiness import registered_endpoint, wait_ready
from scripts.preflight import available_memory_gib, engines


def production_settings(root):
    root = Path(root)
    config = dotenv_values(root / ".env")
    pin = (root / "supabase/.temp/project-ref").read_text(encoding="utf-8").strip()
    if not re.fullmatch("[a-z0-9]{20}", pin):
        raise RuntimeError("PRODUCTION_PROJECT_PIN_INVALID")
    parsed = urlsplit(config.get("SUPABASE_URL") or "")
    if (
        parsed.scheme != "https"
        or parsed.hostname != pin + ".supabase.co"
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or parsed.username
    ):
        raise RuntimeError("PRODUCTION_PROJECT_MISMATCH")
    if config.get("SUPABASE_EXPECTED_PROJECT_REF") not in (None, "", pin):
        raise RuntimeError("PRODUCTION_PROJECT_PIN_CONFLICT")
    if not (config.get("SUPABASE_PUBLISHABLE_KEY") or "").startswith("sb_publishable_"):
        raise RuntimeError("PRODUCTION_PUBLIC_KEY_REQUIRED")
    return config, pin


def config_check(root):
    # CV/aiortc libraries loaded by preflight must not remain duplicated in the
    # long-lived launcher while the actual backend loads its own vision engines.
    result = subprocess.run(
        [sys.executable, "-m", "scripts.check_config", "--root", str(root)],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    try:
        rows = json.loads(result.stdout)
    except (ValueError, TypeError):
        raise RuntimeError("LIVE_PREREQUISITE_CHECK_FAILED") from None
    if not isinstance(rows, list):
        raise RuntimeError("LIVE_PREREQUISITE_CHECK_FAILED")
    if result.returncode and not any(row.get("status") == "FAIL" for row in rows):
        raise RuntimeError("LIVE_PREREQUISITE_CHECK_FAILED")
    return rows


def child_environment(root, config, pin, marker):
    env = {
        **os.environ,
        **{key: str(value) for key, value in config.items() if value is not None},
        "PYTHON_DOTENV_DISABLED": "1",
    }
    env.update(
        SUPABASE_EXPECTED_PROJECT_REF=pin,
        WORLDOUTLOUD_ENVIRONMENT="production",
        WORLDOUTLOUD_READ_ONLY="false",
        WOL_BACKEND_INSTANCE=marker,
        WOL_DEMO_INSTANCE="",
        CLEANUP_ENABLED="false",
        SUPABASE_SECRET_KEY="",
        SUPABASE_SERVICE_ROLE_KEY="",
        FRAME_SELECTION_MIN_INTERVAL_SECONDS="10",
    )
    for key in (
        "YOLO_MODEL",
        "YOLO_LABELS",
        "TESSDATA_DIR",
        "EMBEDDING_MODEL_DIR",
        "GEMINI_FREE_TIER_RECEIPT",
        "GEMINI_USAGE_FILE",
    ):
        if env.get(key):
            env[key] = str((root / env[key]).resolve())
    return env


def public_ready(origin, marker, pin, client):
    response = client.get(origin + "/api/config")
    response.raise_for_status()
    cfg = response.json()
    if (
        cfg.get("backend_instance") != marker
        or cfg.get("deployment_environment") != "production"
        or cfg.get("supabase_project_ref") != pin
    ):
        raise RuntimeError("LIVE_BACKEND_IDENTITY_MISMATCH")
    if (
        not cfg.get("supabase_configured")
        or not cfg.get("semantic_search")
        or cfg.get("read_only")
        or cfg.get("cleanup_configured")
    ):
        raise RuntimeError("LIVE_BACKEND_COMPONENTS_NOT_READY")
    if (
        client.get(origin + "/api/status").status_code != 401
        or client.get(origin + "/api/observations").status_code != 401
    ):
        raise RuntimeError("LIVE_PRIVATE_GATE_FAILED")
    if client.get(origin + "/").status_code != 200:
        raise RuntimeError("DASHBOARD_NOT_READY")
    return cfg


def runtime_gates(config, new_engines=True):
    """Report independent resource/provider blockers together; never weaken either gate."""
    ram = available_memory_gib()
    providers = {kind: eligibility(kind, config) for kind in ("vision", "live")}
    errors = ["LIVE_FREE_RAM_BELOW_3GIB"] if new_engines and ram < 3 else []
    errors += [
        kind.upper() + ":" + status["error"]
        for kind, status in providers.items()
        if status.get("error")
    ]
    return {
        "available_ram_gib": round(ram, 2),
        "minimum_ram_gib": 3,
        "gemini": {
            kind: {
                "available": status.get("available", False),
                "error": status.get("error"),
            }
            for kind, status in providers.items()
        },
        "blockers": errors,
    }


def reusable_backend(root, port, pin):
    """Reuse only the recorded, pinned local production instance; never commandeer a port."""
    local = "http://127.0.0.1:" + str(port)
    with httpx.Client(timeout=3, trust_env=False) as client:
        try:
            response = client.get(local + "/api/config")
        except httpx.RequestError:
            return None
        response.raise_for_status()
        cfg = response.json()
        receipt = json.loads(
            (Path(root) / "tmp/live-endpoint.json").read_text(encoding="utf-8")
        )
        if receipt.get("local_url") != local or not receipt.get("backend_instance"):
            raise RuntimeError("UNVERIFIED_EXISTING_BACKEND")
        public_ready(local, receipt["backend_instance"], pin, client)
        return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8003)
    parser.add_argument("--https-endpoint")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--ready-timeout", type=int, default=180)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    backend = tunnel = None
    log = None
    report = {
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "environment": "production",
        "provider": "local FastAPI",
        "authenticated_owner_acceptance": "NOT TESTED",
        "physical_quest": "NOT TESTED",
        "data_deletions": 0,
        "schema_changes": 0,
        "system_network_changes": 0,
        "state": "STARTING",
    }
    folder = root / "tmp" / ("live-" + secrets.token_hex(8))
    folder.mkdir(parents=True)
    try:
        config, pin = production_settings(root)
        report["supabase_project_ref"] = pin
        existing = reusable_backend(root, args.port, pin)
        if existing:
            gates = runtime_gates(config, new_engines=False)
            if gates["blockers"]:
                raise RuntimeError("; ".join(gates["blockers"]))
            if args.check:
                print(
                    "PASS verified existing local production backend; no new process or public tunnel",
                    flush=True,
                )
                return 0
            if existing.get("https_url"):
                try:
                    wait_ready(
                        existing["https_url"],
                        existing["backend_instance"],
                        timeout=8,
                        instance_field="backend_instance",
                        expected_environment="production",
                        expected_project_ref=pin,
                    )
                    from .publish_quest_endpoint import publish

                    existing["quest_discovery"] = publish(root, existing)
                    (root / "tmp/live-endpoint.json").write_text(
                        json.dumps(existing, indent=2) + "\n", encoding="utf-8"
                    )
                    print(
                        "Reusing verified production backend and HTTPS:",
                        existing["https_url"],
                        flush=True,
                    )
                    return 0
                except RuntimeError:
                    pass
            from .hil_live_acceptance import main as prepare_https

            prepare_https(["--prepare-only"])
            return 0
        failures = [
            row["name"] for row in config_check(root) if row["status"] == "FAIL"
        ]
        if failures:
            raise RuntimeError("LIVE_PREREQUISITES_FAILED: " + ",".join(failures))
        gates = runtime_gates(config)
        report.update(gates)
        print("Runtime prerequisites:", json.dumps(gates), flush=True)
        if gates["blockers"]:
            raise RuntimeError("; ".join(gates["blockers"]))
        print(
            "Starting verified local engines; public endpoint is not ready yet.",
            flush=True,
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", args.port))
        env = child_environment(root, config, pin, secrets.token_hex(12))
        marker = env["WOL_BACKEND_INSTANCE"]
        with httpx.Client(timeout=10, trust_env=False) as client:
            auth_settings = client.get(
                config["SUPABASE_URL"] + "/auth/v1/settings",
                headers={"apikey": config["SUPABASE_PUBLISHABLE_KEY"]},
            )
            auth_settings.raise_for_status()
            if not auth_settings.json().get("external", {}).get("email"):
                raise RuntimeError("PASSWORD_AUTH_UNAVAILABLE")
        report["supabase_auth_settings"] = (
            "PASS real provider public settings; valid owner sign-in still required"
        )
        # Load actual local detector/OCR/embedding engines without sending images or writing a DB.
        saved = {
            key: os.environ.get(key)
            for key in ("YOLO_MODEL", "YOLO_LABELS", "TESSDATA_DIR")
        }
        try:
            os.environ.update({key: env.get(key, "") for key in saved})
            engines(config)
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        report["vision_engines"] = "PASS actual local engines"
        stop_file = folder / "stop.request"
        env.update(
            WOL_LOCAL_PORT=str(args.port),
            WOL_LOCAL_STOP_FILE=str(stop_file),
            WOL_LOCAL_METRICS_FILE=str(folder / "metrics-private.jsonl"),
        )
        local = "http://127.0.0.1:" + str(args.port)
        backend_log = (folder / "backend-private.log").open("wb")
        try:
            backend = subprocess.Popen(
                [sys.executable, "-m", "scripts.serve_local"],
                cwd=root,
                env=env,
                stdout=backend_log,
                stderr=backend_log,
            )
        finally:
            backend_log.close()
        deadline = time.monotonic() + 45
        with httpx.Client(timeout=4, trust_env=False) as client:
            while time.monotonic() < deadline:
                if backend.poll() is not None:
                    raise RuntimeError("OWNED_BACKEND_EXITED")
                try:
                    cfg = public_ready(local, marker, pin, client)
                    break
                except (httpx.RequestError, httpx.HTTPStatusError):
                    time.sleep(0.5)
            else:
                raise RuntimeError("OWNED_BACKEND_START_TIMEOUT")
        endpoint = args.https_endpoint
        if endpoint is None:
            exe = root / "tools/cloudflared/cloudflared.exe"
            if not exe.is_file():
                raise RuntimeError("EXISTING_FREE_TUNNEL_TOOL_MISSING")
            path = folder / "tunnel-private.log"
            log = path.open("wb")
            tunnel = subprocess.Popen(
                [
                    str(exe),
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
            for _ in range(90):
                endpoint = registered_endpoint(path.read_bytes())
                if endpoint:
                    break
                if tunnel.poll() is not None:
                    break
                time.sleep(0.5)
            if not endpoint:
                raise RuntimeError("FREE_TUNNEL_NOT_REGISTERED")
        report["https"] = wait_ready(
            endpoint,
            marker,
            args.ready_timeout,
            instance_field="backend_instance",
            expected_environment="production",
            expected_project_ref=pin,
        )
        public_stop = folder / "stop-public.request"
        report.update(
            state="SOFTWARE_READY_OWNER_LOGIN_PENDING",
            local_url=local,
            https_url=endpoint,
            backend_instance=marker,
            cleanup_enabled=False,
            storage_interval_seconds=10,
            streaming="NOT TESTED; signaling readiness does not prove RTP",
            stop_file=str(stop_file),
            stop_public_file=str(public_stop),
            backend_pid=backend.pid,
            tunnel_pid=tunnel.pid if tunnel else None,
        )
        (root / "tmp/live-endpoint.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        from .publish_quest_endpoint import publish

        try:
            report["quest_discovery"] = publish(root, report)
        except RuntimeError as error:
            report["quest_discovery"] = {"error": str(error)}
        (root / "tmp/live-endpoint.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        print("Production-account local backend:", local, flush=True)
        print("VERIFIED HTTPS:", endpoint, flush=True)
        print(
            "Supabase project:",
            pin,
            "| existing production accounts only | cleanup OFF",
            flush=True,
        )
        print(
            "Production Quest APK: launch for automatic discovery/account sign-in. B stops; A restarts. Normal permission dialogs only. Discovery:",
            report.get("quest_discovery"),
            flush=True,
        )
        print(
            "Owner authentication and actual camera/RTP/voice remain pending. No password is collected by this launcher. Ctrl+C stops its owned services.",
            flush=True,
        )
        if not args.check:
            renew_discovery = time.monotonic() + (
                6 * 3600 if report["quest_discovery"].get("published") else 60
            )
            while (
                backend.poll() is None
                and (tunnel is None or tunnel.poll() is None)
                and not stop_file.exists()
            ):
                if tunnel is not None and time.monotonic() >= renew_discovery:
                    try:
                        report["quest_discovery"] = publish(root, report)
                    except RuntimeError as error:
                        print(
                            "Discovery renewal failed, retrying in 60 seconds:",
                            str(error),
                            flush=True,
                        )
                        renew_discovery = time.monotonic() + 60
                    else:
                        renew_discovery = time.monotonic() + 6 * 3600
                if tunnel is not None and public_stop.exists():
                    try:
                        publish(root, clear=True)
                    except RuntimeError:
                        pass
                    tunnel.terminate()
                    tunnel.wait(timeout=15)
                    tunnel = None
                    snapshot = json.loads(
                        (root / "tmp/live-endpoint.json").read_text(encoding="utf-8")
                    )
                    if snapshot.get("backend_instance") == marker:
                        snapshot.update(
                            state="LOCAL_ONLY_PUBLIC_TUNNEL_STOPPED",
                            https_url=None,
                            tunnel_pid=None,
                        )
                        (root / "tmp/live-endpoint.json").write_text(
                            json.dumps(snapshot, indent=2) + "\n", encoding="utf-8"
                        )
                    print(
                        "Owned public tunnel stopped; verified local production backend remains running.",
                        flush=True,
                    )
                time.sleep(0.5)
            if not stop_file.exists():
                raise RuntimeError("OWNED_LIVE_SERVICE_EXITED")
    except KeyboardInterrupt:
        report["stopped"] = "Ctrl+C"
    except Exception as error:
        report.update(
            state="BLOCKED",
            error=str(error)
            if isinstance(error, RuntimeError)
            else type(error).__name__,
        )
        print("BLOCKED:", report["error"], flush=True)
        return 1
    finally:
        if report.get("quest_discovery", {}).get("published"):
            try:
                from .publish_quest_endpoint import publish

                publish(root, clear=True)
            except RuntimeError:
                pass
        if "stop_file" in locals():
            stop_file.touch(exist_ok=True)
        if backend and backend.poll() is None and "stop_file" in locals():
            try:
                backend.wait(timeout=20)
            except subprocess.TimeoutExpired:
                pass
        for child in (tunnel, backend):
            if child and child.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                        capture_output=True,
                        timeout=10,
                    )
                else:
                    child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
        if log:
            log.close()
        report["owned_services_stopped"] = all(
            child is None or child.poll() is not None for child in (backend, tunnel)
        )
        # Never leave a stopped endpoint advertised as ready to a subsequent device run.
        snapshot = root / "tmp/live-endpoint.json"
        if snapshot.exists() and "backend_instance" in report:
            existing = json.loads(snapshot.read_text(encoding="utf-8"))
            if existing.get("backend_instance") == report["backend_instance"]:
                existing.update(
                    state="STOPPED",
                    owned_services_stopped=report["owned_services_stopped"],
                )
                snapshot.write_text(
                    json.dumps(existing, indent=2) + "\n", encoding="utf-8"
                )
        (folder / "result.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
