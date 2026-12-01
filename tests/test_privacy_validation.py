import cv2
import numpy as np

from backend.services.vision import privacy


def test_face_free_monitor_and_chair_are_not_covered_by_large_masks():
    image = np.full((240, 320, 3), 210, np.uint8)
    cv2.rectangle(image, (10, 10), (140, 100), (20, 20, 20), 5)
    cv2.putText(image, "SCREEN", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.rectangle(image, (180, 80), (290, 160), (80, 120, 160), -1)
    assert np.array_equal(privacy.redact(image), image)


def test_low_confidence_or_inconsistent_landmarks_do_not_cover_objects(monkeypatch):
    class Model:
        def detect(self, image):
            return None, np.array(
                [
                    [10, 10, 100, 100, *([0] * 10), 0.99],
                    [10, 10, 100, 100, *([40] * 10), 0.1],
                ],
                dtype=np.float32,
            )

    monkeypatch.setattr(privacy, "detector", lambda: Model())
    image = np.random.default_rng(4).integers(0, 255, (320, 320, 3), dtype=np.uint8)
    mask, _ = privacy.face_regions(image)
    assert not mask.any()


def test_valid_face_mask_is_solid_before_jpeg_and_margin_is_bounded(monkeypatch):
    class Model:
        def detect(self, image):
            return None, np.array(
                [
                    [
                        100,
                        100,
                        80,
                        100,
                        120,
                        130,
                        160,
                        130,
                        140,
                        150,
                        125,
                        175,
                        155,
                        175,
                        0.99,
                    ]
                ],
                dtype=np.float32,
            )

    monkeypatch.setattr(privacy, "detector", lambda: Model())
    image = np.random.default_rng(5).integers(0, 255, (320, 320, 3), dtype=np.uint8)
    mask, meta = privacy.face_regions(image)
    safe = privacy.redact(image)
    assert np.all(safe[mask != 0] == 96) and np.array_equal(
        safe[mask == 0], image[mask == 0]
    )
    assert 0 < meta["coverage"] < 0.6
