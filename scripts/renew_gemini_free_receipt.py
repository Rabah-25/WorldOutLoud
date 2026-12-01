"""Refresh existing local proof after the owner verifies Free status in AI Studio."""

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values

from backend.services.assistant.gemini_policy import (
    LIVE_MODEL,
    PROJECT_ID,
    VISION_MODEL,
    eligibility,
)


def renew(config, path, models_client):
    previous = json.loads(path.read_text(encoding="utf-8"))
    if (
        previous.get("project_id") != PROJECT_ID
        or config.get("GEMINI_PROJECT_ID", PROJECT_ID) != PROJECT_ID
        or previous.get("key_project_verified") is not True
        or previous.get("tier") != "Free"
        or previous.get("billing_attached") is not False
        or previous.get("key_sha256")
        != hashlib.sha256((config.get("GEMINI_API_KEY") or "").encode()).hexdigest()
    ):
        raise ValueError("Existing verified account or key binding does not match.")

    for model, method in (
        (VISION_MODEL, "generateContent"),
        (LIVE_MODEL, "bidiGenerateContent"),
    ):
        response = models_client.get(model)
        if response.status_code != 200 or method not in response.json().get(
            "supportedGenerationMethods", []
        ):
            raise ValueError(f"Provider metadata does not verify {model}.")

    previous["checked_at"] = datetime.now(timezone.utc).isoformat()
    previous["latest_owner_confirmation"] = (
        "Owner verified unchanged project, Free billing status, key and visible quotas in AI Studio."
    )
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as stream:
        pending = Path(stream.name)
        try:
            json.dump(previous, stream, indent=2)
            stream.write("\n")
            stream.close()
            staged = {**config, "GEMINI_FREE_TIER_RECEIPT": str(pending)}
            if any(
                eligibility(kind, staged).get("error") for kind in ("vision", "live")
            ):
                raise ValueError(
                    "The staged receipt or Gemini settings did not pass verification."
                )
            os.replace(pending, path)
        finally:
            pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-free-unchanged",
        action="store_true",
        help="I verified Free tier without paid billing, the same key and unchanged displayed quotas in my normal AI Studio browser.",
    )
    if not parser.parse_args().confirm_free_unchanged:
        parser.error(
            "Verify the existing project in AI Studio and use --confirm-free-unchanged only if all checks match."
        )
    root = Path(__file__).resolve().parents[1]
    config = dotenv_values(root / ".env")
    path = (
        root / (config.get("GEMINI_FREE_TIER_RECEIPT") or "tmp/gemini-free-tier.json")
    ).resolve()
    if not path.is_relative_to(root / "tmp"):
        raise SystemExit(
            "The existing receipt must be inside the project's private tmp directory."
        )
    try:
        with httpx.Client(
            base_url="https://generativelanguage.googleapis.com/v1beta/models/",
            headers={"x-goog-api-key": config.get("GEMINI_API_KEY") or ""},
            timeout=12,
            trust_env=False,
        ) as client:
            renew(config, path, client)
    except (OSError, KeyError, TypeError, httpx.HTTPError):
        raise SystemExit(
            "Could not verify the existing receipt and both provider models."
        ) from None
    except ValueError:
        raise SystemExit(
            "Receipt refresh rejected. Check the existing account binding, model availability and settings."
        ) from None
    print("Verified both model endpoints and refreshed the existing Free-tier receipt.")


if __name__ == "__main__":
    main()
