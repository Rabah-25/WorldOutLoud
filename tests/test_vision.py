import cv2
import numpy as np
from backend.vision import Vision


def test_blur_and_repeat_rejected(monkeypatch):
    monkeypatch.delenv('YOLO_MODEL', raising=False)
    monkeypatch.setattr('backend.vision.shutil.which', lambda _: None)
    vision = Vision()
    assert vision.process(np.zeros((200, 200, 3), np.uint8)) is None
    image = np.random.default_rng(4).integers(0, 255, (200, 200, 3), np.uint8)
    result = vision.process(image)
    assert result and cv2.imdecode(np.frombuffer(result[0], np.uint8), 1) is not None
    vision.last_saved = 0
    assert vision.process(image) is None
