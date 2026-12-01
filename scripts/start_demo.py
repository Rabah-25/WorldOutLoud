"""Foreground disposable demo; Ctrl+C stops only the child this launcher owns."""

import argparse
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values


def monitor(local, private, child, once=False, account="A"):
    """Report only the explicitly selected disposable account's authenticated media counters."""
    token = None
    expires = 0
    previous = None
    with httpx.Client(timeout=15, trust_env=False) as client:
        try:
            while child.poll() is None:
                try:
                    if not token or time.monotonic() >= expires:
                        response = client.post(
                            local + "/api/auth/login",
                            json={
                                "email": private["SUPABASE_TEST_EMAIL_A"],
                                "password": private["SUPABASE_TEST_PASSWORD_A"],
                            },
                        )
                        response.raise_for_status()
                        session = response.json()
                        token = session["access_token"]
                        expires = time.monotonic() + max(
                            1, session.get("expires_in", 60) - 30
                        )
                    response = client.get(
                        local + "/api/status",
                        headers={"Authorization": "Bearer " + token},
                    )
                    response.raise_for_status()
                    state = response.json()
                    age = state.get("frame_age_ms")
                    fresh = bool(state.get("stream") and age is not None and age < 3000)
                    message = (
                        "Streaming state (disposable account "
                        + account
                        + "): "
                        + ("fresh received media" if fresh else "waiting or stale")
                        + "; publisher="
                        + str(state.get("publisher_state"))
                        + "; received="
                        + str(state["metrics"]["received"])
                    )
                    media = next(
                        (
                            item
                            for item in state.get("rtc", [])
                            if item.get("publisher")
                        ),
                        None,
                    )
                    if media:
                        message += (
                            "; RTP="
                            + str(media.get("inbound_rtp_packets"))
                            + "; pair="
                            + str(media.get("selected_pairs", []))
                        )
                    if message != previous:
                        print(message, flush=True)
                        previous = message
                    if once:
                        return
                    time.sleep(5)
                except (
                    httpx.RequestError,
                    httpx.HTTPStatusError,
                    ValueError,
                    KeyError,
                ) as error:
                    token = None
                    code = (
                        "HTTP " + str(error.response.status_code)
                        if isinstance(error, httpx.HTTPStatusError)
                        else type(error).__name__
                    )
                    print(
                        "Status monitor unavailable: "
                        + code
                        + "; check stored disposable authentication/backend.",
                        flush=True,
                    )
                    if once:
                        raise SystemExit("AUTHENTICATED_STATUS_NOT_VERIFIED") from None
                    time.sleep(30)
            if child.poll() is not None:
                raise SystemExit("BACKEND_EXITED_UNEXPECTEDLY")
        finally:
            if token:
                try:
                    client.post(
                        local + "/api/auth/logout",
                        headers={"Authorization": "Bearer " + token},
                    )
                except httpx.RequestError:
                    pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path)
    parser.add_argument("endpoint", nargs="?")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--tunnel", action="store_true")
    parser.add_argument("--verify-rtc", action="store_true")
    parser.add_argument("--ready-timeout", type=int, default=180)
    parser.add_argument("--account", choices=("A", "B"), default="A")
    args = parser.parse_args()
    root = args.assets.resolve()
    endpoint = args.endpoint.rstrip("/") if args.endpoint else None
    if args.verify_rtc and not args.tunnel:
        raise SystemExit("Synthetic HTTPS test requires the owned disposable tunnel")
    if args.tunnel and endpoint:
        raise SystemExit(
            "Choose either a managed test tunnel or an existing HTTPS origin"
        )
    if endpoint:
        u = urlsplit(endpoint)
        if (
            u.scheme != "https"
            or not u.hostname
            or u.username
            or u.password
            or u.query
            or u.fragment
            or u.path
        ):
            raise SystemExit("Expected an HTTPS origin without credentials or a path")
    from .check_config import check, demo_gemini, demo_ice

    missing = [row["name"] for row in check(root, True) if row["status"] == "FAIL"]
    if missing:
        raise SystemExit("Missing/invalid local prerequisites: " + ", ".join(missing))
    private = dotenv_values(root / ".env.disposable")
    production = dotenv_values(root / ".env")
    if args.account == "B":
        for field in ("EMAIL", "PASSWORD"):
            a, b = "SUPABASE_TEST_" + field + "_A", "SUPABASE_TEST_" + field + "_B"
            private[a], private[b] = private[b], private[a]
    ref = private.get("SUPABASE_TEST_PROJECT_REF")
    if (
        not production.get("SUPABASE_URL")
        or private.get("DISPOSABLE_AUTHORIZED") != "true"
        or not ref
        or private.get("SUPABASE_URL") != "https://" + ref + ".supabase.co"
        or private["SUPABASE_URL"] == production["SUPABASE_URL"]
        or not private.get("SUPABASE_PUBLISHABLE_KEY")
    ):
        raise SystemExit("Separate authorized disposable configuration required")
    env = {**os.environ, **{k: "" for k in production}, "PYTHON_DOTENV_DISABLED": "1"}
    for k in ("YOLO_MODEL", "YOLO_LABELS", "TESSDATA_DIR", "EMBEDDING_MODEL_DIR"):
        if production.get(k):
            env[k] = str((root / production[k]).resolve())
    env.update(demo_ice(private, production))
    marker = secrets.token_hex(12)
    env.update(
        WOL_DEMO_INSTANCE=marker,
        WORLDOUTLOUD_ENVIRONMENT="disposable",
        SUPABASE_EXPECTED_PROJECT_REF=ref,
        SUPABASE_URL=private["SUPABASE_URL"],
        SUPABASE_PUBLISHABLE_KEY=private["SUPABASE_PUBLISHABLE_KEY"],
        CLEANUP_ENABLED="false",
        SUPABASE_SECRET_KEY="",
        SUPABASE_SERVICE_ROLE_KEY="",
        ENABLE_SEMANTIC_SEARCH="true",
        WORLDOUTLOUD_READ_ONLY="false",
    )
    env.update(demo_gemini(root))
    from backend.services.vision.selection_policy import DEMO_INTERVAL_SECONDS

    env["FRAME_SELECTION_MIN_INTERVAL_SECONDS"] = str(DEMO_INTERVAL_SECONDS)
    print(
        "Demo storage: at most1selected observation/10s; continuous video is independent.",
        flush=True,
    )
    local = "http://127.0.0.1:8002"
    child = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8002",
            "--no-access-log",
        ],
        env=env,
    )
    tunnel = log = None
    try:
        for _ in range(100):
            if child.poll() is not None:
                raise SystemExit(
                    "Demo exited; check diagnostics and port 8002 ownership"
                )
            try:
                cfg = httpx.get(local + "/api/config", timeout=1).json()
                if cfg.get("demo_instance") == marker and cfg["supabase_configured"]:
                    break
            except (ValueError, httpx.RequestError):
                pass
            time.sleep(0.5)
        else:
            raise SystemExit("Isolated backend did not become ready")
        if not cfg.get("semantic_search"):
            raise SystemExit("BACKEND_COMPONENTS_NOT_READY")
        for kind in ("vision", "live"):
            ai = cfg["gemini_" + kind]
            print(
                "Gemini "
                + kind
                + ": "
                + ai["status"]
                + "; "
                + str(
                    ai.get("error")
                    or "eligibility verified; real execution not implied"
                ),
                flush=True,
            )
        print("Laptop dashboard:", local, flush=True)
        if args.tunnel:
            exe = root / "tools/cloudflared/cloudflared.exe"
            folder = root / "tmp" / ("demo-tunnel-" + marker)
            folder.mkdir(parents=True)
            # Keep private diagnostic logs after failure; never publish an unverified hostname.
            path = Path(folder) / "tunnel.txt"
            log = path.open("wb")
            try:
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
                for _ in range(60):
                    from .https_readiness import registered_endpoint

                    ready_endpoint = registered_endpoint(path.read_bytes())
                    if ready_endpoint:
                        endpoint = ready_endpoint
                        break
                    if tunnel.poll() is not None:
                        break
                    time.sleep(0.5)
                if not endpoint:
                    raise SystemExit(
                        "Tunnel not registered; inspect private log: " + str(path)
                    )
                from .https_readiness import wait_ready

                events = []
                result = {"status": "FAIL", "stage": "READINESS_INTERRUPTED"}
                try:
                    result = wait_ready(
                        endpoint, marker, args.ready_timeout, events=events
                    )
                except RuntimeError as error:
                    result = {"status": "FAIL", "stage": str(error)}
                    raise SystemExit(
                        "Temporary HTTPS endpoint not verified: "
                        + str(error)
                        + "; private trace: "
                        + str(folder)
                    ) from None
                finally:
                    (folder / "readiness.json").write_text(
                        json.dumps({"result": result, "events": events}, indent=2)
                    )
                print(
                    "READY: verified Quest/dashboard HTTPS endpoint:",
                    endpoint,
                    flush=True,
                )
                print(
                    "Quest stopped/online: Y sets this HTTPS origin; X starts native email/password login. Use the same selected disposable account in the dashboard. No headset settings changes.",
                    flush=True,
                )
                if args.verify_rtc:
                    subprocess.run(
                        [
                            sys.executable,
                            "-m",
                            "scripts.verify_disposable_tunnel",
                            endpoint,
                            str(root),
                        ],
                        check=True,
                        timeout=160,
                    )
                else:
                    monitor(
                        local, private, child, once=args.check, account=args.account
                    )
            finally:
                if tunnel and tunnel.poll() is None:
                    tunnel.terminate()
                    tunnel.wait(timeout=10)
                log.close()
            return
        if endpoint:
            from .https_readiness import wait_ready

            wait_ready(endpoint, marker, args.ready_timeout)
            print("Quest HTTPS endpoint:", endpoint, flush=True)
        else:
            print(
                "Quest HTTPS endpoint: unavailable until an authorized trusted HTTPS proxy forwards to this instance.",
                flush=True,
            )
        if args.check:
            if (
                httpx.get(local + "/api/observations").status_code != 401
                or httpx.get(local + "/").status_code != 200
            ):
                raise SystemExit("Private gate or dashboard unavailable")
            monitor(local, private, child, once=True, account=args.account)
            print(
                "PASS: dashboard, disposable config, anonymous denial, authenticated status.",
                flush=True,
            )
        else:
            monitor(local, private, child, account=args.account)
    except KeyboardInterrupt:
        pass
    finally:
        if child.poll() is None:
            child.terminate()
        child.wait(timeout=10)


if __name__ == "__main__":
    main()
