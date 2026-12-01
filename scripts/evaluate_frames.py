"""Synthetic reproducible selector experiment, not real scene accuracy evidence."""

import json
import time
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from backend.services.vision.vision import Vision


def main():
    rng = np.random.default_rng(42)
    scene = rng.integers(0, 255, (240, 320, 3), np.uint8)
    frames = [scene.copy() for _ in range(20)]
    frames += [cv2.GaussianBlur(scene, (41, 41), 12) for _ in range(20)]
    frames += [255 - scene for _ in range(20)]
    vision = Vision(load_model=False)
    latencies, saved = [], []
    with patch("backend.services.vision.ocr.recognize", return_value=""):
        for index, frame in enumerate(frames):
            start = time.perf_counter()
            with patch(
                "backend.services.vision.vision.time.monotonic",
                return_value=100 + index,
            ):
                result = vision.process(frame)
            latencies.append((time.perf_counter() - start) * 1000)
            if result:
                saved.append(index)
    assert saved == [0, 40], saved
    result = {
        "kind": "synthetic selector experiment, no OCR/model",
        "input_frames": 60,
        "save_all_count": 60,
        "selected_count": len(saved),
        "selected_indices": saved,
        "selector_median_ms": float(np.median(latencies)),
        "selector_p95_ms": float(np.percentile(latencies, 95)),
        "resolution": "320x240",
        "seed": 42,
    }
    output = Path("evidence/performance/synthetic-selection.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
