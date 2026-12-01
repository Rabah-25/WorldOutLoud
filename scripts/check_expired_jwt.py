"""Actual short-lived JWT verification in an explicitly authorized disposable project.
Temporarily changes only that project's Auth TTL and restores the observed prior TTL.
"""

import argparse
import asyncio
import json
import subprocess
import time
from pathlib import Path

import httpx
from dotenv import dotenv_values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--environment", default=".env.disposable")
    args = parser.parse_args()
    root = Path.cwd()
    values = dotenv_values(args.environment)
    production = dotenv_values(".env")
    ref = values.get("SUPABASE_TEST_PROJECT_REF")
    if (
        values.get("DISPOSABLE_AUTHORIZED") != "true"
        or not ref
        or values.get("SUPABASE_URL") == production.get("SUPABASE_URL")
        or values.get("SUPABASE_URL") != "https://" + ref + ".supabase.co"
    ):
        raise SystemExit("Separate authorized disposable project required")
    work = root / "tmp/disposable-expiry"
    (work / "supabase").mkdir(parents=True, exist_ok=True)
    config = work / "supabase/config.toml"
    config.write_text('project_id="worldoutloud-expiry-test"\n[auth]\njwt_expiry=60\n')
    cli = str(root / "node_modules/.bin/supabase.cmd")

    def command(action):
        result = subprocess.run(
            [cli, "config", action, "--remote=" + ref, "--workdir", str(work), "--yes"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode:
            raise RuntimeError(
                "Disposable config " + action + " failed; no credentials printed"
            )
        return json.loads(result.stdout)

    diff = command("diff")
    updates = [row for row in diff["changes"] if row.get("class") == "update"]
    if len(updates) != 1 or updates[0]["path"] != ["auth", "jwt_expiry"]:
        raise SystemExit(
            "Only one declared JWT expiry change is allowed; inspect disposable config manually"
        )
    previous = updates[0]["remote"]

    async def verify():
        async with httpx.AsyncClient(timeout=20) as client:
            data = None
            for _ in range(10):
                response = await client.post(
                    values["SUPABASE_URL"] + "/auth/v1/token",
                    params={"grant_type": "password"},
                    headers={"apikey": values["SUPABASE_PUBLISHABLE_KEY"]},
                    json={
                        "email": values["SUPABASE_TEST_EMAIL_A"],
                        "password": values["SUPABASE_TEST_PASSWORD_A"],
                    },
                )
                response.raise_for_status()
                data = response.json()
                if data["expires_in"] <= 120:
                    break
                await asyncio.sleep(6)
            if data["expires_in"] > 120:
                raise RuntimeError("Auth TTL did not propagate in bounded time")
            headers = {
                "apikey": values["SUPABASE_PUBLISHABLE_KEY"],
                "Authorization": "Bearer " + data["access_token"],
            }
            before = await client.get(
                values["SUPABASE_URL"] + "/auth/v1/user", headers=headers
            )
            before.raise_for_status()
            deadline = time.monotonic() + 140
            after = None
            while time.monotonic() < deadline:
                if time.time() > data["expires_at"] + 2:
                    after = await client.get(
                        values["SUPABASE_URL"] + "/auth/v1/user", headers=headers
                    )
                    if after.status_code in (401, 403):
                        break
                await asyncio.sleep(1)
            if after is None or after.status_code not in (401, 403):
                raise RuntimeError("Provider-signed expired JWT not rejected")
            return {
                "kind": "actual provider-signed JWT expiry on authorized disposable Auth project",
                "lifetime_seconds": data["expires_in"],
                "before_expiry_status": before.status_code,
                "after_expiry_status": after.status_code,
                "production_auth_changed": False,
                "tokens_logged": False,
            }

    try:
        command("push")
        report = asyncio.run(verify())
    finally:
        config.write_text(
            'project_id="worldoutloud-expiry-test"\n[auth]\njwt_expiry='
            + str(previous)
            + "\n"
        )
        command("push")
    report["disposable_prior_ttl_restored"] = True
    Path("evidence/test-results/disposable-expired-jwt.json").write_text(
        json.dumps(report, indent=2)
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
