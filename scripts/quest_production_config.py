"""Build the public account binding without packaging private account credentials."""

import hashlib
import json
import subprocess
from pathlib import Path

from dotenv import dotenv_values

PROJECT = "ggwckgaqubsxaztmgian"
DISCOVERY = "https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev/api/quest/discovery"


def production_account(root):
    root = Path(root)
    private = root / ".env.quest-production"
    if subprocess.run(
        ["git", "check-ignore", "--quiet", str(private)], cwd=root
    ).returncode:
        raise ValueError("PRODUCTION_ACCOUNT_FILE_MUST_BE_GIT_IGNORED")
    values = dotenv_values(private)
    email = values.get("WOL_PRODUCTION_EMAIL") or ""
    password = values.get("WOL_PRODUCTION_PASSWORD") or ""
    config = dotenv_values(root / ".env")
    if config.get("SUPABASE_URL") != "https://" + PROJECT + ".supabase.co":
        raise ValueError("PRODUCTION_PROJECT_MISMATCH")
    if not ("@" in email and len(email) <= 254 and 0 < len(password) <= 256):
        raise ValueError("POPULATE_IGNORED_ENV_QUEST_PRODUCTION_LOCALLY")
    return {
        "email": email,
        "password": password,
        "project_ref": PROJECT,
        "discovery_url": DISCOVERY,
    }


def run_editor(command, env, root, hil):
    """Stage only the account fingerprint and public endpoints for the Editor."""
    asset = (
        Path(root) / "quest/WorldOutLoud/Assets/Resources/WorldOutLoudProduction.json"
    )
    if asset.exists():
        raise ValueError("STALE_PRODUCTION_BUILD_ASSET_REQUIRES_REVIEW")
    account = None
    try:
        if not hil:
            private = production_account(root)
            account = {key: private[key] for key in ("project_ref", "discovery_url")}
            account["account_sha256"] = hashlib.sha256(
                private["email"].strip().lower().encode()
            ).hexdigest()
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_text(json.dumps(account), encoding="utf-8")
        return subprocess.run(command, env=env, timeout=1200), account
    finally:
        if asset.exists():
            asset.unlink()
        if asset.with_suffix(".json.meta").exists():
            asset.with_suffix(".json.meta").unlink()
