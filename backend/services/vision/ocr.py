"""Local English/French Tesseract with bounded contrast/resolution preparation."""

import importlib.util
import os
import shutil
import subprocess
from pathlib import Path

import cv2


def available():
    directory = os.getenv("TESSDATA_DIR")
    native = bool(
        directory
        and all(
            (Path(directory) / (lang + ".traineddata")).is_file()
            for lang in ("eng", "fra")
        )
        and importlib.util.find_spec("tesserocr")
    )
    return native or bool(shutil.which("tesseract"))


def prepare(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    scale = min(2, 1280 / max(h, w))
    gray = cv2.resize(
        gray, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_CUBIC
    )
    if gray.std() < 45:
        gray = cv2.createCLAHE(2, (8, 8)).apply(gray)
    return cv2.medianBlur(gray, 3)


def recognize(image):
    gray = prepare(image)
    directory = os.getenv("TESSDATA_DIR")
    if directory:
        import tesserocr

        with tesserocr.PyTessBaseAPI(
            path=directory, lang="eng+fra", psm=tesserocr.PSM.AUTO
        ) as api:
            api.SetImageBytes(
                gray.tobytes(), gray.shape[1], gray.shape[0], 1, gray.shape[1]
            )
            return api.GetUTF8Text().strip()
    executable = shutil.which("tesseract")
    if not executable:
        return ""
    ok, png = cv2.imencode(".png", gray)
    if not ok:
        raise ValueError("OCR encoding failed")
    result = subprocess.run(
        [executable, "stdin", "stdout", "-l", "eng+fra"],
        input=png.tobytes(),
        capture_output=True,
        timeout=15,
    )
    if result.returncode:
        raise RuntimeError("OCR failed; verify eng/fra data")
    return result.stdout.decode("utf-8").strip()
