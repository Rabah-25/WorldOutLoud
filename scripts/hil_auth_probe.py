"""Bounded real password grants; only sanitized outcomes/issuer hostnames leave RAM."""

import argparse
import base64
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def issuer_host(token):
    payload = token.split(".")[1]
    data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    return urlsplit(data.get("iss", "")).hostname


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin")
    args = parser.parse_args()
    private = ROOT / ".env.hardware-test"
    if subprocess.run(
        ["git", "check-ignore", "--quiet", str(private)], cwd=ROOT
    ).returncode:
        raise SystemExit("Credential file must be Git-ignored")
    credentials = dotenv_values(private)
    body = {
        "email": credentials.get("WOL_HIL_EMAIL") or "",
        "password": credentials.get("WOL_HIL_PASSWORD") or "",
    }
    if not all(body.values()):
        raise SystemExit(
            "BLOCKED: populate local ignored credentials; never send them in chat"
        )
    config = dotenv_values(ROOT / ".env")
    project = urlsplit(config["SUPABASE_URL"]).hostname
    owners = []
    report = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "project_host": project,
        "linked_project_ref": (ROOT / "supabase/.temp/project-ref").read_text().strip(),
        "tests": {},
        "production_mutations": "normal test grants, refresh and own-session logout only; no users or stored records changed",
    }
    origin = (
        args.origin
        or json.loads((ROOT / "tmp/live-endpoint.json").read_text())["https_url"]
    )
    sources = [
        (
            "permanent_dashboard",
            "https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev/api/auth/login",
            {},
        ),
        ("live_backend", origin + "/api/auth/login", {}),
        (
            "direct_local_project",
            config["SUPABASE_URL"] + "/auth/v1/token?grant_type=password",
            {"apikey": config["SUPABASE_PUBLISHABLE_KEY"]},
        ),
    ]
    try:
        with httpx.Client(
            timeout=20, trust_env=False, follow_redirects=False
        ) as client:
            for name, url, headers in sources:
                response = client.post(url, json=body, headers=headers)
                result = {"http": response.status_code}
                data = response.json()
                if response.is_success and isinstance(data.get("access_token"), str):
                    result["jwt_issuer_host"] = issuer_host(data["access_token"])
                    if result["jwt_issuer_host"] == project:
                        checked = client.get(
                            config["SUPABASE_URL"] + "/auth/v1/user",
                            headers={
                                "apikey": config["SUPABASE_PUBLISHABLE_KEY"],
                                "Authorization": "Bearer " + data["access_token"],
                            },
                        )
                        result["local_project_token_verified"] = (
                            checked.status_code == 200
                        )
                        if checked.status_code == 200:
                            owners.append(checked.json()["id"])
                    else:
                        raise RuntimeError("JWT_PROJECT_MISMATCH")
                    refresh_url = (
                        url.replace("grant_type=password", "grant_type=refresh_token")
                        if name == "direct_local_project"
                        else url.rsplit("/", 1)[0] + "/refresh"
                    )
                    refreshed = client.post(
                        refresh_url,
                        json={"refresh_token": data["refresh_token"]},
                        headers=headers,
                    )
                    result["refresh_http"] = refreshed.status_code
                    if refreshed.status_code == 200:
                        renewed = refreshed.json()
                        verify = client.get(
                            config["SUPABASE_URL"] + "/auth/v1/user",
                            headers={
                                "apikey": config["SUPABASE_PUBLISHABLE_KEY"],
                                "Authorization": "Bearer " + renewed["access_token"],
                            },
                        )
                        result["refreshed_token_verified"] = verify.status_code == 200
                        if verify.status_code == 200:
                            owners.append(verify.json()["id"])
                        ended = client.post(
                            config["SUPABASE_URL"] + "/auth/v1/logout",
                            params={"scope": "local"},
                            headers={
                                "apikey": config["SUPABASE_PUBLISHABLE_KEY"],
                                "Authorization": "Bearer " + renewed["access_token"],
                            },
                        )
                        result["refreshed_session_logout_http"] = ended.status_code
                        renewed.clear()
                    result["status"] = (
                        "AUTOMATED PASS normal real login and refresh"
                        if result.get("local_project_token_verified")
                        and result.get("refreshed_token_verified")
                        else "FAILED"
                    )
                else:
                    # Fixed enum only. Never save provider error text, credentials or tokens.
                    code = (
                        data.get("error_code") or data.get("code") or data.get("detail")
                    )
                    allowed = {
                        "invalid_credentials",
                        "email_not_confirmed",
                        "over_request_rate_limit",
                        "AUTH_CREDENTIALS_REJECTED",
                        "SUPABASE_AUTH_UNAVAILABLE",
                        "SUPABASE_RATE_LIMIT",
                        "AUTH_PROVIDER_UNAVAILABLE",
                    }
                    result.update(
                        status="FAILED",
                        provider_code=code
                        if code in allowed
                        else "UNCLASSIFIED_PROVIDER_ERROR",
                    )
                report["tests"][name] = result
                data.clear()
                response.close()
                print(name, json.dumps(result))
    finally:
        body.clear()
        credentials.clear()
    report["same_authenticated_owner"] = (
        len(owners) == 6
        and len(set(owners)) == 1
        and all(
            row.get("local_project_token_verified")
            and row.get("refreshed_token_verified")
            for row in report["tests"].values()
        )
    )
    owners.clear()
    (ROOT / "evidence/test-results/hil-auth-comparison.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
