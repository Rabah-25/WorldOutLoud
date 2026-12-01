"""Storage pacing only; capture, detection and RTP run independently."""

import math
import os

DEFAULT_INTERVAL_SECONDS = 5
DEMO_INTERVAL_SECONDS = 10
DEMO_DURATION_SECONDS = 300


def selection_interval(settings=None):
    settings = os.environ if settings is None else settings
    try:
        value = float(
            settings.get(
                "FRAME_SELECTION_MIN_INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS
            )
        )
    except (TypeError, ValueError):
        raise ValueError("INVALID_FRAME_SELECTION_INTERVAL") from None
    if not math.isfinite(value) or not 5 <= value <= 60:
        raise ValueError("INVALID_FRAME_SELECTION_INTERVAL")
    return value


def demo_storage_plan():
    # Include the initial frame and endpoint: a conservative one-capture-session bound.
    return {
        "duration_seconds": DEMO_DURATION_SECONDS,
        "selection_interval_seconds": DEMO_INTERVAL_SECONDS,
        "observations": math.ceil(DEMO_DURATION_SECONDS / DEMO_INTERVAL_SECONDS) + 1,
        "questions": 20,
    }
