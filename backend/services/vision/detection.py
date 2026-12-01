"""Local OpenCV-DNN inference for the pinned official Meta YOLOv9t ONNX."""

from pathlib import Path
from threading import Lock

import cv2
import numpy as np


class OnnxDetector:
    def __init__(self, path, labels):
        self.lock = Lock()
        self.net = cv2.dnn.readNetFromONNX(str(path))
        self.names = Path(labels).read_text().splitlines()
        if len(self.names) != 80:
            raise ValueError("Expected the matching 80 COCO labels")

    def detect(self, image, confidence=0.45):
        h, w = image.shape[:2]
        scale = min(640 / w, 640 / h)
        nw, nh = round(w * scale), round(h * scale)
        left, top = (640 - nw) // 2, (640 - nh) // 2
        canvas = np.full((640, 640, 3), 114, np.uint8)
        canvas[top : top + nh, left : left + nw] = cv2.resize(image, (nw, nh))
        # Cancellation cannot stop a native OpenCV call already running in a worker.
        with self.lock:
            self.net.setInput(
                cv2.dnn.blobFromImage(canvas, 1 / 255.0, (640, 640), swapRB=True)
            )
            predictions = self.net.forward().copy()
        if predictions.shape != (1, 84, 8400):
            raise ValueError("Unsupported YOLO output schema")
        return self.decode(predictions[0].T, w, h, scale, left, top, confidence)

    def decode(self, rows, width, height, scale, left, top, confidence):
        results = []
        scores = rows[:, 4:]
        classes = scores.argmax(axis=1)
        best = scores.max(axis=1)
        # Class-aware NMS avoids suppressing overlapping different categories.
        for category in np.unique(classes[best >= confidence]):
            selected = rows[(classes == category) & (best >= confidence)]
            boxes = []
            values = []
            for row in selected:
                x, y, w, h = row[:4]
                x1, y1 = (
                    max(0.0, float((x - w / 2 - left) / scale)),
                    max(0.0, float((y - h / 2 - top) / scale)),
                )
                x2, y2 = (
                    min(float(width), float((x + w / 2 - left) / scale)),
                    min(float(height), float((y + h / 2 - top) / scale)),
                )
                if x2 <= x1 or y2 <= y1:
                    continue
                boxes.append([x1, y1, x2 - x1, y2 - y1])
                values.append(float(row[4 + category]))
            for index in np.asarray(
                cv2.dnn.NMSBoxes(boxes, values, confidence, 0.45)
            ).flatten():
                x, y, w, h = boxes[index]
                results.append(
                    {
                        "label": self.names[int(category)],
                        "confidence": values[index],
                        "box": [x, y, x + w, y + h],
                        "distance_m": None,
                    }
                )
        return sorted(results, key=lambda item: item["confidence"], reverse=True)[:50]
