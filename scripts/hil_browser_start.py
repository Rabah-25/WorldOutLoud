"""Credentials go to an isolated browser via stdin, never arguments or files."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--local-viewer", action="store_true")
parser.add_argument("--production-dashboard", action="store_true")
args = parser.parse_args()
private = dotenv_values(root / ".env.hardware-test")
endpoint = json.loads((root / "tmp/live-endpoint.json").read_text())
origin = endpoint["https_url"]
if args.production_dashboard:
    from scripts.quest_production_config import DISCOVERY, production_account

    account = production_account(root)
    private = {
        "WOL_HIL_EMAIL": account["email"],
        "WOL_HIL_PASSWORD": account["password"],
    }
    account.clear()
    origin = DISCOVERY.split("/api/")[0]
    config = httpx.get(origin + "/api/config", timeout=20, trust_env=False).json()
    if config.get("backend_instance") != endpoint["backend_instance"]:
        raise SystemExit("Permanent dashboard backend identity mismatch")
if args.local_viewer:
    origin = endpoint["local_url"]
    parsed = urlsplit(origin)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.username
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise SystemExit("Only verified loopback viewer allowed")
    config = httpx.get(origin + "/api/config", timeout=10, trust_env=False).json()
    if config.get("backend_instance") != endpoint["backend_instance"]:
        raise SystemExit("Loopback backend identity mismatch")
try:
    payload = json.dumps(
        {
            "email": private["WOL_HIL_EMAIL"],
            "password": private["WOL_HIL_PASSWORD"],
            "url": origin,
        }
    )
    samples = int(os.environ.get("WOL_HIL_BROWSER_SAMPLES", "55"))
    if not 5 <= samples <= 300:
        raise ValueError("Bounded browser sample count required")
    result = subprocess.run(
        ["node", "scripts/hil_browser_live.mjs"],
        input=payload,
        text=True,
        cwd=root,
        timeout=samples * 2 + 90,
        capture_output=True,
    )
    print(result.stdout)
    if result.returncode:
        print("Browser observer failed without exporting private exception text")
finally:
    payload = ""
    private.clear()
