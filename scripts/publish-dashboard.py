"""Publish the tested dashboard, using only the production public Supabase identity."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
prod = dotenv_values(root / ".env")
test = dotenv_values(root / ".env.disposable")
url = prod.get("SUPABASE_URL", "")
key = prod.get("SUPABASE_PUBLISHABLE_KEY", "")
if not (
    re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", url)
    and key.startswith("sb_publishable_")
    and test.get("SUPABASE_URL")
    and test["SUPABASE_URL"] != url
):
    raise SystemExit(
        "Production and disposable project identities must be verified first."
    )
sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
dashboard_paths = [
    "dashboard",
    "vite.config.js",
    "wrangler.jsonc",
    "package.json",
    "package-lock.json",
]
if subprocess.check_output(
    ["git", "status", "--porcelain", "--untracked-files=all", "--", *dashboard_paths],
    cwd=root,
):
    raise SystemExit("Commit reviewed dashboard source before deploying.")
subprocess.run(
    ["npm.cmd" if os.name == "nt" else "npm", "run", "build"], cwd=root, check=True
)
with tempfile.TemporaryDirectory() as directory:
    bindings = Path(directory) / "bindings.json"
    bindings.write_text(
        json.dumps({"PRODUCTION_SUPABASE_URL": url, "PRODUCTION_PUBLISHABLE_KEY": key}),
        encoding="utf-8",
    )
    subprocess.run(
        [
            os.getenv("WOL_WRANGLER", "wrangler"),
            "deploy",
            "--config",
            "wrangler.jsonc",
            "--secrets-file",
            str(bindings),
            "--message",
            sha,
        ],
        cwd=root,
        check=True,
        env={**os.environ, "WRANGLER_SEND_METRICS": "false"},
    )
