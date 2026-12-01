import cv2
import numpy as np

from backend.services.vision.vision import Vision


def test_blur_and_repeat_rejected(monkeypatch):
    monkeypatch.delenv("YOLO_MODEL", raising=False)
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)
    vision = Vision()
    assert vision.process(np.zeros((200, 200, 3), np.uint8)) is None
    image = np.random.default_rng(4).integers(0, 255, (200, 200, 3), np.uint8)
    result = vision.process(image)
    assert result and cv2.imdecode(np.frombuffer(result[0], np.uint8), 1) is not None
    vision.last_saved = 0
    assert vision.process(image) is None


def test_jpeg_is_bounded_for_private_bucket(monkeypatch):
    monkeypatch.delenv("YOLO_MODEL", raising=False)
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)
    image = np.random.default_rng(8).integers(0, 255, (480, 640, 3), np.uint8)
    result = Vision().process(image)
    assert result and len(result[0]) <= 150000


def test_orientation_preserves_asymmetric_pixels():
    from backend.services.vision.vision import orient_image

    image = np.arange(4 * 7 * 3, dtype=np.uint8).reshape(4, 7, 3)
    for rotation in (0, 90, 180, 270):
        source = np.rot90(image, rotation // 90).copy()
        assert np.array_equal(orient_image(source, rotation), image)
        assert np.array_equal(orient_image(cv2.flip(source, 1), rotation, True), image)


def test_selection_rejects_light_changes_and_remembers_recent_scene(monkeypatch):
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)
    vision = Vision(load_model=False)
    image = np.random.default_rng(7).integers(20, 200, (256, 256, 3), np.uint8)
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 100)
    assert vision.process(image)
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 110)
    assert vision.process(cv2.add(image, np.full_like(image, 15))) is None
    changed = image.copy()
    cv2.rectangle(changed, (10, 10), (100, 100), (255, 255, 255), -1)
    assert vision.process(changed)
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 120)
    assert vision.process(image) is None
    assert len(vision.recent) == 2


def test_selection_has_maximum_frequency(monkeypatch):
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)
    vision = Vision(load_model=False)
    image = np.random.default_rng(9).integers(0, 255, (256, 256, 3), np.uint8)
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 100)
    assert vision.process(image)
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 102)
    assert vision.process(255 - image) is None


def test_missing_detector_does_not_download_or_disable_backend(monkeypatch):
    monkeypatch.setenv("YOLO_MODEL", "definitely-not-an-installed-model.pt")
    vision = Vision()
    assert vision.model is None
    assert vision.detector_error == "LOCAL_DETECTOR_UNAVAILABLE"


def test_current_description_does_not_modify_storage_selector(monkeypatch):
    monkeypatch.setattr(
        "backend.services.vision.ocr.recognize", lambda image: "ACTUAL TEST FIXTURE"
    )
    vision = Vision(load_model=False)
    image = np.random.default_rng(10).integers(0, 255, (256, 256, 3), np.uint8)
    assert vision.process(image)
    previous = vision.previous.copy()
    saved_at = vision.last_saved
    recent = len(vision.recent)
    assert vision.describe(255 - image)[1] == "ACTUAL TEST FIXTURE"
    assert (
        np.array_equal(vision.previous, previous)
        and vision.last_saved == saved_at
        and len(vision.recent) == recent
    )


def test_demo_storage_pacing_leaves_video_independent(monkeypatch):
    from backend.services.vision.selection_policy import demo_storage_plan

    monkeypatch.setenv("FRAME_SELECTION_MIN_INTERVAL_SECONDS", "10")
    vision = Vision(load_model=False)
    vision.last_saved = 100
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 106)
    image = np.random.default_rng(21).integers(0, 255, (200, 200, 3), np.uint8)
    assert vision.process(image) is None
    monkeypatch.setattr("backend.services.vision.vision.time.monotonic", lambda: 110)
    monkeypatch.setattr(vision, "describe", lambda _: ("selected", "", [], 100))
    assert vision.process(image)
    assert demo_storage_plan()["observations"] == 31
    assert (
        demo_storage_plan()["selection_interval_seconds"] == vision.selection_interval
    )


def test_invalid_storage_pacing_cannot_expand_storage_rate():
    import pytest

    from backend.services.vision.selection_policy import selection_interval

    for value in ("0", "-5", "4", "nan", "inf", "61", "broken"):
        with pytest.raises(ValueError):
            selection_interval({"FRAME_SELECTION_MIN_INTERVAL_SECONDS": value})
    assert selection_interval({}) == 5
