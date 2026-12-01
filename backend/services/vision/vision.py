"""Bounded frame selection; optional pretrained detector and Tesseract OCR."""

import os
import shutil
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np

from backend.services.vision.detection import OnnxDetector
from backend.services.vision.privacy import redact

# Bound the shared OpenCV pool while inference and privacy viewers run concurrently.
cv2.setNumThreads(2)


def orient_image(image, rotation=0, mirrored=False):
    """Canonical analysis pixels: undo source mirroring, then rotate clockwise."""
    if rotation not in (0, 90, 180, 270):
        raise ValueError("Rotation must be 0, 90, 180 or 270")
    if mirrored:
        image = cv2.flip(image, 1)
    if rotation:
        image = cv2.rotate(
            image,
            {
                90: cv2.ROTATE_90_CLOCKWISE,
                180: cv2.ROTATE_180,
                270: cv2.ROTATE_90_COUNTERCLOCKWISE,
            }[rotation],
        )
    return image


class Vision:
    def __init__(self, model=None, load_model=True):
        from backend.services.vision.selection_policy import selection_interval

        self.selection_interval = selection_interval()
        self.previous = None
        self.last_saved = 0
        self.model = model
        self.recent = []
        self.timings = {}
        weights = os.getenv("YOLO_MODEL") if load_model else None
        self.detector_error = None
        if weights:
            try:
                if not Path(weights).is_file():
                    raise FileNotFoundError()
                if weights.lower().endswith(".onnx"):
                    self.model = OnnxDetector(weights, os.environ["YOLO_LABELS"])
                else:
                    from ultralytics import YOLO

                    self.model = YOLO(weights)
            except Exception:
                self.model = None
                self.detector_error = "LOCAL_DETECTOR_UNAVAILABLE"

    def process(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        thumb = cv2.resize(cv2.GaussianBlur(gray, (5, 5), 0), (64, 64)).astype(float)
        now = time.monotonic()
        if sharpness < 40 or (
            self.last_saved and now - self.last_saved < self.selection_interval
        ):
            return None
        # A bounded recent-scene buffer rejects repeats even after looking elsewhere.
        # Compare lighting-normalized pixels and the most changed 8x8 patch, so a
        # new sign inside a largely unchanged scene can still be retained.
        if self.previous is None:
            self.recent = []  # Failed upload resets selection intent.
        for previous in self.recent:
            delta = thumb - previous
            delta = np.abs(delta - np.median(delta))
            patches = delta.reshape(8, 8, 8, 8).mean(axis=(1, 3))
            if delta.mean() < 9 and patches.max() < 28:
                return None
        result = self.describe(image)
        if result is None:
            return None
        self.previous, self.last_saved = thumb, now
        self.recent = (self.recent + [thumb])[-8:]
        return result

    def describe(self, image):
        """Fresh in-memory reasoning without changing the storage selector history."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if sharpness < 40:
            return None
        enhanced = image
        if gray.mean() < 65:
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            lab[:, :, 0] = cv2.createCLAHE(2, (8, 8)).apply(lab[:, :, 0])
            enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        ocr_start = time.perf_counter()
        text = ""
        from backend.services.vision.ocr import recognize

        text = recognize(enhanced)
        self.timings["ocr_ms"] = round((time.perf_counter() - ocr_start) * 1000, 2)
        detection_start = time.perf_counter()
        objects = []
        if self.model is not None and hasattr(self.model, "detect"):
            objects = self.model.detect(enhanced)
        elif self.model is not None:
            result = self.model.predict(enhanced, verbose=False, conf=0.45)[0]
            for box in result.boxes:
                objects.append(
                    {
                        "label": result.names[int(box.cls.item())],
                        "confidence": float(box.conf.item()),
                        "box": box.xyxy[0].tolist(),
                        "distance_m": None,
                    }
                )
        self.timings["detection_ms"] = round(
            (time.perf_counter() - detection_start) * 1000, 2
        )
        objects = [
            {
                **item,
                "source": "backend_yolov9t"
                if isinstance(self.model, OnnxDetector)
                else "backend_yolo",
                "coordinate_space": "analysis_image_pixels",
            }
            for item in objects
        ]
        privacy_start = time.perf_counter()
        enhanced = redact(enhanced)
        self.timings["privacy_ms"] = round(
            (time.perf_counter() - privacy_start) * 1000, 2
        )
        for quality in (70, 50, 35):
            ok, jpg = cv2.imencode(
                ".jpg", enhanced, [cv2.IMWRITE_JPEG_QUALITY, quality]
            )
            if ok and len(jpg) <= 150000:
                break
        if not ok:
            raise ValueError("Image encoding failed")
        if len(jpg) > 150000:
            raise ValueError("Selected image exceeds private bucket limit")
        return jpg.tobytes(), text, objects, sharpness
