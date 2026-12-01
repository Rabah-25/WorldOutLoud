"""Fail-closed, server-only eligibility and bounded per-project request accounting.
Receipt is owner-verified evidence, not an API key presence heuristic.
"""

import hashlib
import json
import math
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from backend.repositories.supabase_repository import CloudError

VISION_MODEL = "gemini-3.5-flash-lite"
LIVE_MODEL = "gemini-3.8-live"
PROJECT_ID = "gen-lang-client-0825900537"
lock = threading.Lock()
observed = {}


def positive_limit(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def valid_limit(value):
    # None means not displayed/unspecified, never an invented unlimited quota.
    return value is None or value == "unlimited" or positive_limit(value)


def reached(count, limit):
    return positive_limit(limit) and count >= limit


def model(kind):
    return (
        (os.getenv("GEMINI_VISION_MODEL") or VISION_MODEL)
        if kind == "vision"
        else (os.getenv("GEMINI_LIVE_MODEL") or LIVE_MODEL)
    )


def eligibility(kind, settings=None):
    config = os.environ if settings is None else settings
    selected = (
        (config.get("GEMINI_VISION_MODEL") or VISION_MODEL)
        if kind == "vision"
        else (config.get("GEMINI_LIVE_MODEL") or LIVE_MODEL)
    )
    base = {
        "model": selected,
        "available": False,
        "status": "BLOCKED",
        "account_tier": "unverified",
        "billing_attached": "unverified",
        "quotas": None,
    }

    def blocked(code):
        return {**base, "error": code}

    if not config.get("GEMINI_API_KEY"):
        return blocked("GEMINI_KEY_MISSING")
    if selected != (VISION_MODEL if kind == "vision" else LIVE_MODEL):
        return blocked("GEMINI_MODEL_NOT_APPROVED")
    try:
        receipt = json.loads(
            Path(
                config.get("GEMINI_FREE_TIER_RECEIPT", "tmp/gemini-free-tier.json")
            ).read_text(encoding="utf-8")
        )
        checked = datetime.fromisoformat(receipt["checked_at"].replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - checked).total_seconds()
        limits = receipt["models"][selected]
        fresh = 0 <= age <= 86400
        free = receipt["tier"] == "Free" and receipt["billing_attached"] is False
        same_key = (
            receipt["key_sha256"]
            == hashlib.sha256(config["GEMINI_API_KEY"].encode()).hexdigest()
        )
        project_known = (
            receipt["project_id"] == config.get("GEMINI_PROJECT_ID", PROJECT_ID)
            and receipt.get("key_project_verified") is True
        )
        quotas_verified = all(
            k in limits and valid_limit(limits[k]) for k in ("rpm", "rpd", "tpm")
        ) and positive_limit(limits["tpm"])
        sessions = limits.get("concurrent_sessions")
        live_quota_verified = sessions is None or positive_limit(sessions)
        if not (
            fresh
            and free
            and same_key
            and project_known
            and quotas_verified
            and live_quota_verified
            and limits["available"] is True
        ):
            return blocked("GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED")
    except (OSError, ValueError, TypeError, KeyError):
        return blocked("GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED")
    base.update(
        account_tier="Free",
        billing_attached=False,
        quotas=limits,
        eligibility_checked_at=checked.isoformat(),
    )
    gate = "ALLOW_CLOUD_IMAGES" if kind == "vision" else "ALLOW_GEMINI_LIVE"
    if config.get(gate) != "true" or config.get("FREE_TIER_CONFIRMED") != "true":
        return {**base, "error": "GEMINI_CONSENT_OR_ENABLEMENT_MISSING"}
    result = observed.get(selected, {})
    if (
        result.get("_key_hash")
        != hashlib.sha256(config["GEMINI_API_KEY"].encode()).hexdigest()
    ):
        result = {}
    result = {k: v for k, v in result.items() if not k.startswith("_")}
    return {
        **base,
        "status": "ELIGIBLE_NOT_TESTED"
        if not result.get("last_success")
        else "PROVIDER_VERIFIED",
        "available": bool(result.get("last_success"))
        and result.get("blocked_until", 0) <= time.time(),
        "error": None,
        **result,
    }


def require(kind):
    status = eligibility(kind)
    if status.get("error"):
        raise CloudError(status["error"])
    return status


def next_day():
    now = datetime.now(ZoneInfo("America/Los_Angeles"))
    return datetime.combine(
        now.date() + timedelta(days=1), datetime.min.time(), tzinfo=now.tzinfo
    ).timestamp()


def reserve(kind, input_tokens):
    status = require(kind)
    selected = status["model"]
    limits = status["quotas"]
    now = time.time()
    if (
        not isinstance(input_tokens, int)
        or isinstance(input_tokens, bool)
        or input_tokens < 0
    ):
        raise CloudError("GEMINI_TOKEN_ESTIMATE_INVALID")
    path = Path(os.getenv("GEMINI_USAGE_FILE", "tmp/gemini-usage.json"))
    with lock:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            data = {}
        except (OSError, ValueError):
            raise CloudError("GEMINI_USAGE_LEDGER_UNREADABLE") from None
        if not isinstance(data, dict):
            raise CloudError("GEMINI_USAGE_LEDGER_UNREADABLE")
        # Fingerprint isolates counters after a legitimately different project/key is configured.
        key = (
            hashlib.sha256(os.environ["GEMINI_API_KEY"].encode()).hexdigest()
            + ":"
            + selected
        )
        entry = data.get(key, {})
        day = datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
        if entry.get("day") != day:
            entry = {"day": day, "requests": 0, "window": [], "blocked_until": 0}
        if entry.get("blocked_until", 0) > now:
            raise CloudError("GEMINI_RATE_OR_QUOTA")
        window = [row for row in entry["window"] if now - row[0] < 60]
        if (
            reached(entry["requests"], limits["rpd"])
            or reached(len(window), limits["rpm"])
            or sum(row[1] for row in window) + input_tokens > limits["tpm"]
        ):
            raise CloudError("GEMINI_LOCAL_QUOTA_GUARD")
        entry.update(
            requests=entry["requests"] + 1, window=window + [[now, input_tokens]]
        )
        data[key] = entry
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(data), encoding="utf-8")
            temporary.replace(path)
        except OSError:
            raise CloudError("GEMINI_USAGE_LEDGER_UNWRITABLE") from None
        observed.setdefault(selected, {}).update(
            requests_this_process=observed.get(selected, {}).get(
                "requests_this_process", 0
            )
            + 1,
            requests_today=entry["requests"],
        )
    return selected


def success(selected):
    observed.setdefault(selected, {}).update(
        last_success=datetime.now(timezone.utc).isoformat(),
        last_error=None,
        blocked_until=0,
        _key_hash=hashlib.sha256(os.environ["GEMINI_API_KEY"].encode()).hexdigest(),
    )


def quota(kind, retry_after=None):
    selected = model(kind)
    # No Retry-After does not establish a daily quota. Numeric RPD stays enforced by reserve.
    delay = 60.0
    try:
        candidate = float(retry_after)
        if math.isfinite(candidate) and candidate > 0:
            delay = max(1, candidate)
    except (TypeError, ValueError):
        pass
    until = time.time() + delay
    observed.setdefault(selected, {}).update(
        last_error="GEMINI_RATE_OR_QUOTA",
        blocked_until=until,
        last_success=None,
        _key_hash=hashlib.sha256(os.environ["GEMINI_API_KEY"].encode()).hexdigest(),
    )
    path = Path(os.getenv("GEMINI_USAGE_FILE", "tmp/gemini-usage.json"))
    with lock:
        try:
            data = json.loads(path.read_text())
            key = (
                hashlib.sha256(os.environ["GEMINI_API_KEY"].encode()).hexdigest()
                + ":"
                + selected
            )
            data[key]["blocked_until"] = until
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(data))
            temporary.replace(path)
        except (OSError, ValueError, KeyError):
            pass


def retry_after(kind):
    """Application retry scheduling, never a fabricated provider quota dimension."""
    now = time.time()
    status = eligibility(kind)
    until = status.get("blocked_until", 0)
    path = Path(os.getenv("GEMINI_USAGE_FILE", "tmp/gemini-usage.json"))
    with lock:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            key = (
                hashlib.sha256(os.environ["GEMINI_API_KEY"].encode()).hexdigest()
                + ":"
                + model(kind)
            )
            entry = data.get(key, {})
            until = max(until, entry.get("blocked_until", 0))
            limits = status.get("quotas") or {}
            if entry.get("day") == datetime.now(
                ZoneInfo("America/Los_Angeles")
            ).date().isoformat() and reached(
                entry.get("requests", 0), limits.get("rpd")
            ):
                until = max(until, next_day())
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return max(1, math.ceil(until - now)) if until > now else 60


def failure(kind, code):
    selected = model(kind)
    observed.setdefault(selected, {}).update(
        last_error=code,
        last_success=None,
        _key_hash=hashlib.sha256(os.environ["GEMINI_API_KEY"].encode()).hexdigest(),
    )
