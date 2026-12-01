"""Publish a verified, expiring laptop endpoint through existing Cloudflare OAuth only."""

import argparse
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from scripts.quest_production_config import DISCOVERY, PROJECT


def wrangler_command():
    configured = os.getenv("WOL_WRANGLER") or shutil.which("wrangler")
    if configured:
        return [configured]
    cache = Path(os.getenv("LOCALAPPDATA", "")) / "npm-cache/_npx"
    entries = list(cache.glob("*/node_modules/wrangler/bin/wrangler.js"))
    if not entries:
        raise RuntimeError("EXISTING_WRANGLER_REQUIRED")
    return ["node", str(max(entries, key=lambda p: p.stat().st_mtime))]


def document(receipt, client):
    from scripts.start_live import public_ready

    origin = receipt.get("https_url", "")
    if not re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com", origin):
        raise RuntimeError("VERIFIED_QUICK_TUNNEL_REQUIRED")
    public_ready(origin, receipt["backend_instance"], PROJECT, client)
    return dict(
        backend_url=origin,
        backend_instance=receipt["backend_instance"],
        environment="production",
        project_ref=PROJECT,
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=12)).isoformat(),
    )


def publish(root, receipt=None, clear=False):
    try:
        return _publish(root, receipt, clear)
    except (httpx.RequestError, subprocess.TimeoutExpired) as error:
        raise RuntimeError("CLOUDFLARE_DISCOVERY_TRANSIENT_FAILURE") from error


def _publish(root, receipt, clear):
    root = Path(root)
    with httpx.Client(timeout=20, trust_env=False) as client:
        value = None if clear else document(receipt, client)
        result = subprocess.run(
            [
                *wrangler_command(),
                "secret",
                "put",
                "QUEST_PRODUCTION_ENDPOINT",
                "--config",
                "wrangler.jsonc",
            ],
            cwd=root,
            input=json.dumps(value),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=90,
            env={**os.environ, "WRANGLER_SEND_METRICS": "false"},
        )
        if result.returncode:
            raise RuntimeError("CLOUDFLARE_ENDPOINT_PUBLICATION_FAILED")
        for attempt in range(12):
            response = client.get(DISCOVERY)
            if clear and response.status_code == 503:
                break
            if not clear and response.status_code == 200 and response.json() == value:
                break
            if attempt < 11:
                time.sleep(1)
        else:
            raise RuntimeError(
                "DISCOVERY_CLEAR_NOT_YET_VISIBLE"
                if clear
                else "DISCOVERY_PUBLICATION_NOT_YET_VISIBLE"
            )
    return {
        "published": not clear,
        "cleared": clear,
        "project_ref": PROJECT,
        "discovery_url": DISCOVERY,
        "credentials_published": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--clear", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    receipt = json.loads((root / "tmp/live-endpoint.json").read_text())
    print(json.dumps(publish(root, receipt, args.clear)))


if __name__ == "__main__":
    main()
