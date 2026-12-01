"""Observe natural expiry of one normal production test session; no TTL/settings changes."""

import base64
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
report = {
    "started_utc": datetime.now(timezone.utc).isoformat(),
    "scope": "real normal test grant expiry; no modified JWT or provider settings",
}
credentials = dotenv_values(root / ".env.hardware-test")
endpoint = json.loads((root / "tmp/live-endpoint.json").read_text())
grant = None
try:
    with httpx.Client(timeout=20, trust_env=False) as client:
        response = client.post(
            endpoint["local_url"] + "/api/auth/login",
            json={
                "email": credentials["WOL_HIL_EMAIL"],
                "password": credentials["WOL_HIL_PASSWORD"],
            },
        )
        credentials.clear()
        response.raise_for_status()
        grant = response.json()
        token = grant["access_token"]
        part = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
        expiry = float(claims["exp"])
        claims.clear()
        report["initial_status_http"] = client.get(
            endpoint["local_url"] + "/api/status",
            headers={"Authorization": "Bearer " + token},
        ).status_code
        if report["initial_status_http"] != 200:
            raise RuntimeError("INITIAL_AUTHORIZATION_FAILED")
        report["natural_expiry_utc"] = datetime.fromtimestamp(
            expiry, timezone.utc
        ).isoformat()
        remaining = expiry - time.time()
        if not 0 < remaining <= 7200:
            raise RuntimeError("EXPIRY_WAIT_OUTSIDE_BOUNDED_TEST")
        (root / "tmp/production-auth-expiry-progress.json").write_text(
            json.dumps(report)
        )
        print(
            "Waiting for natural test-token expiry; no credential values exported",
            flush=True,
        )
        while time.time() < expiry + 6:
            time.sleep(min(10, max(0.1, expiry + 6 - time.time())))
        report["expired_status_http"] = client.get(
            endpoint["local_url"] + "/api/status",
            headers={"Authorization": "Bearer " + token},
        ).status_code
        refreshed = client.post(
            endpoint["local_url"] + "/api/auth/refresh",
            json={"refresh_token": grant["refresh_token"]},
        )
        report["refresh_http"] = refreshed.status_code
        if refreshed.status_code == 200:
            renewed = refreshed.json()
            ended = client.post(
                endpoint["local_url"] + "/api/auth/logout",
                headers={"Authorization": "Bearer " + renewed["access_token"]},
            )
            report["own_session_logout_http"] = ended.status_code
            renewed.clear()
        report["status"] = (
            "PASS real natural expiry and refresh"
            if report["expired_status_http"] == 401 and report["refresh_http"] == 200
            else "FAILED"
        )
except Exception as error:
    report.update(status="BLOCKED", error=type(error).__name__)
finally:
    credentials.clear()
    if grant:
        grant.clear()
    (root / "evidence/test-results/production-natural-auth-expiry.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print("Natural expiry result:", report.get("status"), flush=True)
