"""Local only: compare decoded JPEG face regions against annotated public-domain fixture."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import cv2
import numpy as np

from backend.services.vision.privacy import protected_jpeg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture", type=Path)
    args = ap.parse_args()
    data = args.fixture.read_bytes()
    image = cv2.imdecode(np.frombuffer(data, np.uint8), 1)
    if image.shape[:2] != (512, 512):
        raise ValueError("Expected the documented 512x512 astronaut fixture")
    small = cv2.resize(image, (160, 160))
    cases = [
        ("frontal", image, [(205, 85)]),
        ("two", np.hstack([image, image]), [(205, 85), (717, 85)]),
        ("sideways", cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE), [(426, 205)]),
        ("small", small, [(64, 27)]),
        ("cropped", image[:, 205:], [(12, 85)]),
        ("dimmed", cv2.convertScaleAbs(image, alpha=0.45), [(205, 85)]),
    ]
    results = {}
    for name, picture, points in cases:
        raw = cv2.imencode(".jpg", picture)[1].tobytes()
        start = time.perf_counter()
        out = protected_jpeg(raw)
        elapsed = (time.perf_counter() - start) * 1000
        decoded = cv2.imdecode(np.frombuffer(out, np.uint8), 1)
        results[name] = {
            "all_face_centres_masked": all(
                np.abs(decoded[y - 2 : y + 3, x - 2 : x + 3].astype(float) - 96).max()
                <= 8
                for x, y in points
            ),
            "ms": round(elapsed, 1),
        }
    print(
        json.dumps(
            {
                "input_sha256": hashlib.sha256(data).hexdigest(),
                "opencv": cv2.__version__,
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
