"""Paired controlled OCR experiment using authored EN/FR cards; no camera/field claim."""

import hashlib
import json
import os
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.services.vision.ocr import recognize


def main():
    os.environ["TESSDATA_DIR"] = "models/tessdata"
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 44)
    rows = []
    for text in ("EXIT ROOM 204", "SORTIE SALLE 204"):
        card = Image.new("RGB", (900, 200), "white")
        ImageDraw.Draw(card).text((30, 60), text, font=font, fill="black")
        base = np.array(card)[:, :, ::-1].copy()
        for scale in (0.15, 0.25):
            image = cv2.convertScaleAbs(base, alpha=scale)
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            lab[:, :, 0] = cv2.createCLAHE(2, (8, 8)).apply(lab[:, :, 0])
            enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            result = {
                "authored_text": text,
                "brightness_scale": scale,
                "input_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
            }
            for name, picture in (("raw", image), ("enhanced", enhanced)):
                start = time.perf_counter()
                actual = recognize(picture)
                result[name] = {
                    "recognized": actual,
                    "exact": actual.strip() == text,
                    "ms": round((time.perf_counter() - start) * 1000, 2),
                }
            rows.append(result)
    report = {
        "kind": "paired identical authored low-light inputs; actual Tesseract; no field accuracy",
        "opencv": cv2.__version__,
        "results": rows,
        "limitations": [
            "two short authored signs",
            "no blur recovery or physical camera noise",
            "no universal enhancement advantage inferred",
        ],
    }
    Path("evidence/test-results/release-lowlight-ocr.json").write_text(
        json.dumps(report, indent=2)
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
