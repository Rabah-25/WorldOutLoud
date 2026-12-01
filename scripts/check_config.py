"""Local first-run validation. Values and credentials are never printed or sent."""

import argparse
import importlib.util
import json
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values


def demo_ice(private, production):
    from backend.services.streaming.rtc_config import ice_settings

    result = {
        "WEBRTC_STUN_URL": private.get(
            "WEBRTC_STUN_URL",
            production.get("WEBRTC_STUN_URL", "stun:stun.cloudflare.com:3478"),
        )
        or ""
    }
    for key in (
        "WEBRTC_TURN_URL",
        "WEBRTC_TURN_USERNAME",
        "WEBRTC_TURN_CREDENTIAL",
        "WEBRTC_TURN_FREE_CONFIRMED",
    ):
        result[key] = private.get(key, "") or ""
    ice_settings(result)
    return result


def check(root, demo=False):
    root = Path(root)
    config = dotenv_values(root / ".env")
    private = dotenv_values(root / ".env.disposable") if demo else config
    results = []

    def add(name, ok):
        results.append({"name": name, "status": "PASS" if ok else "FAIL"})

    url = urlsplit(private.get("SUPABASE_URL") or "")
    add(
        "SUPABASE_URL",
        url.scheme == "https"
        and bool(url.hostname)
        and url.username is None
        and not (url.query or url.fragment)
        and url.path in ("", "/"),
    )
    key = private.get("SUPABASE_PUBLISHABLE_KEY") or ""
    add("SUPABASE_PUBLISHABLE_KEY", key.startswith("sb_publishable_") and len(key) > 25)
    if demo:
        from fastapi import HTTPException

        try:
            demo_ice(private, config)
            add("WEBRTC_CONFIGURATION", True)
        except HTTPException:
            add("WEBRTC_CONFIGURATION", False)
        ref = private.get("SUPABASE_TEST_PROJECT_REF")
        add(
            "DISPOSABLE_TARGET",
            private.get("DISPOSABLE_AUTHORIZED") == "true"
            and bool(ref)
            and private.get("SUPABASE_URL") == "https://" + str(ref) + ".supabase.co"
            and bool(config.get("SUPABASE_URL"))
            and private.get("SUPABASE_URL") != config.get("SUPABASE_URL"),
        )
    for name in ("YOLO_MODEL", "YOLO_LABELS", "TESSDATA_DIR", "EMBEDDING_MODEL_DIR"):
        if demo or config.get(name):
            add(
                name, bool(config.get(name)) and (root / str(config.get(name))).exists()
            )
    if config.get("TESSDATA_DIR"):
        for lang in ("eng", "fra"):
            add(
                "OCR_" + lang,
                (root / config["TESSDATA_DIR"] / (lang + ".traineddata")).is_file(),
            )
    for name in ("httpx", "cv2", "aiortc", "numpy", "fastapi"):
        add("module:" + name, importlib.util.find_spec(name) is not None)
    if importlib.util.find_spec("cv2"):
        from backend.services.vision.privacy import detector

        try:
            detector()
            add("FACE_MODEL:verified_yunet", True)
        except (ValueError, OSError):
            add("FACE_MODEL:verified_yunet", False)
    from backend.services.assistant.gemini_policy import LIVE_MODEL, VISION_MODEL

    selected = demo_gemini(root) if demo else config
    add(
        "GEMINI_VISION_MODEL_SELECTION",
        (selected.get("GEMINI_VISION_MODEL") or VISION_MODEL) == VISION_MODEL,
    )
    add(
        "GEMINI_LIVE_MODEL_SELECTION",
        (selected.get("GEMINI_LIVE_MODEL") or LIVE_MODEL) == LIVE_MODEL,
    )
    add("dashboard_build", (root / "dist/index.html").is_file())
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    results = check(args.root, args.demo)
    print(json.dumps(results, indent=2))
    raise SystemExit(any(row["status"] == "FAIL" for row in results))


def demo_gemini(root):
    # Only Gemini-specific values are allowed; Supabase production values never follow.
    root = Path(root)
    source = (
        dotenv_values(root / ".env.gemini")
        if (root / ".env.gemini").is_file()
        else dotenv_values(root / ".env")
    )
    keys = (
        "GEMINI_PROJECT_ID",
        "GEMINI_API_KEY",
        "GEMINI_FREE_TIER_RECEIPT",
        "GEMINI_USAGE_FILE",
        "ALLOW_CLOUD_IMAGES",
        "ALLOW_GEMINI_LIVE",
        "FREE_TIER_CONFIRMED",
    )
    result = {key: source.get(key, "") or "" for key in keys}
    result.update(
        {
            key: source.get(key) or value
            for key, value in {
                "GEMINI_VISION_MODEL": "gemini-3.5-flash-lite",
                "GEMINI_LIVE_MODEL": "gemini-3.8-live",
            }.items()
        }
    )
    for key, default in (
        ("GEMINI_FREE_TIER_RECEIPT", "tmp/gemini-free-tier.json"),
        ("GEMINI_USAGE_FILE", "tmp/gemini-usage.json"),
    ):
        result[key] = str((root / (result[key] or default)).resolve())
    return result


if __name__ == "__main__":
    main()
