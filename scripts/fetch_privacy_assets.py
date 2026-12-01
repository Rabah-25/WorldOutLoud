"""Explicit local setup, never a runtime download or external face API."""

import hashlib
from pathlib import Path

import httpx

from backend.services.vision.privacy import MODEL_SHA256, model_path


def main():
    path = model_path()
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != MODEL_SHA256:
            raise SystemExit(
                "Existing face model hash mismatch; preserve and investigate"
            )
        print("Verified local YuNet already present")
        return
    url = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
    response = httpx.get(url, follow_redirects=True, timeout=45, trust_env=False)
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != MODEL_SHA256:
        raise SystemExit("Face model download hash mismatch")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    print("Verified official local YuNet downloaded")


if __name__ == "__main__":
    main()
