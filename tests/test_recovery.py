from datetime import datetime, timedelta, timezone

import cv2
import numpy as np
import pytest

from backend.runtime import user_state as runtime
from backend.services.assistant.answers import memory_window
from backend.services.memory import retrieval
from backend.services.vision import privacy


def test_encoded_face_masks_with_rotation_edges_and_two_sizes(monkeypatch):
    class Detector:
        calls = 0

        def detect(self, image):
            self.calls += 1
            if self.calls != 2:
                return None, None
            # Source boxes in the90x110 rotated view, projected into the320px letterbox.
            scale = 320 / 110
            left = (320 - round(90 * scale)) // 2
            rows = []
            for x, y, w, h in [(0, 0, 20, 20), (30, 30, 35, 34)]:
                points = [
                    (x + 0.25 * w, y + 0.3 * h),
                    (x + 0.75 * w, y + 0.3 * h),
                    (x + 0.5 * w, y + 0.5 * h),
                    (x + 0.3 * w, y + 0.75 * h),
                    (x + 0.7 * w, y + 0.75 * h),
                ]
                rows.append(
                    [
                        left + x * scale,
                        y * scale,
                        w * scale,
                        h * scale,
                        *[
                            v
                            for px, py in points
                            for v in (left + px * scale, py * scale)
                        ],
                        0.99,
                    ]
                )
            return None, np.array(rows, dtype=np.float32)

    model = Detector()
    monkeypatch.setattr(privacy, "detector", lambda: model)
    frame = np.random.default_rng(4).integers(0, 255, (90, 110, 3), dtype=np.uint8)
    encoded = cv2.imencode(".jpg", frame)[1].tobytes()
    recovered = cv2.imdecode(
        np.frombuffer(privacy.protected_jpeg(encoded), np.uint8), 1
    )
    rotated = np.rot90(recovered)
    for region in [rotated[3:16, 3:16], rotated[33:59, 34:58]]:
        assert np.abs(region.astype(float) - 96).max() <= 8
    assert model.calls == 4 and rotated[85:95, 65:75].std() > 20


def test_privacy_unavailable_never_returns_input(monkeypatch):
    monkeypatch.setattr(
        privacy,
        "detector",
        lambda: (_ for _ in ()).throw(ValueError("FACE_MODEL_UNAVAILABLE")),
    )
    with pytest.raises(ValueError, match="FACE_MODEL_UNAVAILABLE"):
        privacy.protected_jpeg(
            cv2.imencode(".jpg", np.zeros((40, 40, 3), np.uint8))[1].tobytes()
        )
    with pytest.raises(ValueError, match="INVALID_PRIVATE_IMAGE"):
        privacy.protected_jpeg(b"broken")


def test_relative_memory_utc():
    now = datetime(2026, 11, 21, 12, tzinfo=timezone.utc)
    for text in ["five minutes ago", "il y a cinq minutes"]:
        assert memory_window(text, now) == tuple(
            (now - timedelta(seconds=n)).isoformat() for n in (330, 270)
        )
    assert memory_window("les dix dernières minutes", now) == (
        (now - timedelta(minutes=10)).isoformat(),
        now.isoformat(),
    )


def test_scoped_vectors_use_only_time_and_session_filtered_candidates(monkeypatch):
    import asyncio

    class Model:
        model_id = "test"

        def encode(self, q):
            return [1.0, 0.0]

    class Repo:
        async def session_evidence(
            self, sid, since, until, query, limit, vectors=False
        ):
            assert (sid, since, until) == ("chosen", "start", "end")
            if not vectors:
                return [{"id": "lexical"}]
            return [
                {"id": key, "embedding_model": "test", "embedding": v}
                for key, v in [("irrelevant", "[0,1]"), ("related", "[1,0]")]
            ]

    monkeypatch.setattr(runtime, "embedder", Model())
    rows = asyncio.run(
        retrieval.scoped_search(Repo(), "chosen", "start", "end", "sortie")
    )
    assert rows == [{"id": "lexical"}, {"id": "related"}]
