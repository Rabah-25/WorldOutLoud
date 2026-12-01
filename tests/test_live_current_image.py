import time
from types import SimpleNamespace

import numpy as np
import pytest

from backend.repositories.supabase_repository import CloudError
from backend.services.assistant import live


def state(age=0):
    return SimpleNamespace(
        live=object(),
        latest_frame=np.random.default_rng(21).integers(0, 255, (80, 120, 3), np.uint8),
        latest_received=time.monotonic() - age,
        latest_timestamp="authored timestamp",
    )


def test_live_image_rejects_stopped_stale_and_blurry_frames(monkeypatch):
    monkeypatch.setattr(
        live,
        "protected_jpeg",
        lambda _: (_ for _ in ()).throw(AssertionError("Must not encode stale data")),
    )
    assert live.current_image(state(3)) is None
    stopped = state()
    stopped.live = None
    assert live.current_image(stopped) is None
    blurry = state()
    blurry.latest_frame[:] = 0
    assert live.current_image(blurry) is None


def test_live_current_image_uses_redaction_and_has_no_archive_identifier(monkeypatch):
    seen = []
    monkeypatch.setattr(
        live, "protected_jpeg", lambda raw: seen.append(raw) or b"redacted fixture"
    )
    image, stamp = live.current_image(state())
    assert (
        image == b"redacted fixture"
        and stamp == "authored timestamp"
        and seen[0].startswith(b"\xff\xd8")
    )


def test_live_current_image_privacy_failure_is_closed(monkeypatch):
    monkeypatch.setattr(
        live,
        "protected_jpeg",
        lambda _: (_ for _ in ()).throw(ValueError("model unavailable")),
    )
    with pytest.raises(CloudError) as error:
        live.current_image(state())
    assert error.value.code == "PRIVACY_PROCESSING_FAILED"
