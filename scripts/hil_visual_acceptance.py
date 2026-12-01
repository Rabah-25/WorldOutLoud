"""Two bounded current-camera requests under explicit owner consent; no saved image export."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--consent-two-selected-images", action="store_true")
    parser.add_argument("--expected-sign", required=True)
    parser.add_argument("--expected-french-color", required=True)
    args = parser.parse_args()
    if not args.consent_two_selected_images:
        raise SystemExit("Explicit selected-image consent required")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    archive = ROOT / ("tmp/hil-visual-" + run_id)
    archive.mkdir()
    endpoint = json.loads((ROOT / "tmp/live-endpoint.json").read_text())
    credentials = dotenv_values(ROOT / ".env.hardware-test")
    results = []
    grant = None
    with httpx.Client(timeout=40, trust_env=False) as client:
        try:
            cfg = client.get(endpoint["local_url"] + "/api/config").json()
            if (
                cfg["backend_instance"] != endpoint["backend_instance"]
                or cfg["supabase_project_ref"] != "ggwckgaqubsxaztmgian"
            ):
                raise RuntimeError("PRODUCTION_INSTANCE_MISMATCH")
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
            headers = {"Authorization": "Bearer " + grant["access_token"]}
            for language, question, expected in [
                ("en", "Read the sign in front of me.", args.expected_sign),
                (
                    "fr",
                    "De quelle couleur est le sac devant moi ?",
                    args.expected_french_color,
                ),
            ]:
                state = client.get(
                    endpoint["local_url"] + "/api/status", headers=headers
                ).json()
                if not state.get("stream"):
                    raise RuntimeError("FRESH_STREAM_REQUIRED")
                started = time.perf_counter()
                response = client.post(
                    endpoint["local_url"] + "/api/ask",
                    headers=headers,
                    json={
                        "question": question,
                        "language": language,
                        "scope": "current",
                        "allow_cloud_images": True,
                    },
                )
                response.raise_for_status()
                data = response.json()
                # Full interpretation remains private for owner review; no personal scene export.
                private = archive / (language + "-private.json")
                private.write_text(
                    json.dumps(data, ensure_ascii=False), encoding="utf-8"
                )
                results.append(
                    {
                        "language": language,
                        "http": response.status_code,
                        "provider": data.get("provider"),
                        "provider_error": data.get("provider_error"),
                        "current_frame_timestamp": data.get("current_frame_timestamp"),
                        "history_saved": data.get("history_saved"),
                        "expected_owner_reference_present": expected.casefold()
                        in data.get("answer", "").casefold(),
                        "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
                        "scope": "real current Quest camera image; owner semantic review still required",
                    }
                )
        finally:
            credentials.clear()
            if grant:
                client.post(
                    endpoint["local_url"] + "/api/auth/logout",
                    headers={"Authorization": "Bearer " + grant["access_token"]},
                )
                grant.clear()
    report = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "maximum_selected_images": 2,
        "automatic_retries": 0,
        "reference_substring_is_not_accuracy": True,
        "results": results,
    }
    (
        ROOT / ("evidence/test-results/production-current-visual-" + run_id + ".json")
    ).write_text(json.dumps(report, indent=2) + "\n")
    (
        ROOT / "evidence/test-results/production-current-visual-acceptance.json"
    ).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
