"""Real local OCR on reproducible rendered EN/FR cards, not physical sign accuracy."""

import json
import os
import re
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.services.vision.ocr import recognize


def main():
    os.environ["TESSDATA_DIR"] = "models/tessdata"
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 44)
    cards = [
        "EXIT ROOM 204",
        "SORTIE SALLE 204",
        "ENTREE PRINCIPALE",
        "PLEASE CLOSE THE DOOR",
    ]
    results = []
    for text in cards:
        image = Image.new("RGB", (900, 200), "white")
        ImageDraw.Draw(image).text((30, 60), text, font=font, fill="black")
        start = time.perf_counter()
        output = recognize(np.array(image)[:, :, ::-1].copy())
        words = lambda s: re.findall(r"\w+", s.casefold())
        expected = words(text)
        actual = words(output)
        results.append(
            {
                "expected": text,
                "recognized": output,
                "exact_words": actual == expected,
                "ms": round((time.perf_counter() - start) * 1000, 2),
            }
        )
    report = {
        "kind": "actual Tesseract eng+fra inference on rendered cards; not camera/sign field accuracy",
        "results": results,
        "exact_card_accuracy": sum(r["exact_words"] for r in results) / len(results),
    }
    Path("evidence/test-results/ocr-rendered-cards.json").write_text(
        json.dumps(report, indent=2)
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
