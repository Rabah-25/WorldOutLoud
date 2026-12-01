"""Local, non-identifying face redaction. Never substitute the input on failure."""

import asyncio
import time
from threading import local

import cv2
import numpy as np
from aiortc import VideoStreamTrack
from av import VideoFrame

POLICY = "opencv-yunet-local-solid-mask-v2"
_models = local()
MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"


def model_path():
    import os
    from pathlib import Path

    return Path(
        os.getenv(
            "FACE_DETECTOR_MODEL", "models/face/face_detection_yunet_2023mar.onnx"
        )
    )


def detector():
    if not hasattr(_models, "face"):
        import hashlib

        path = model_path()
        if (
            not path.is_file()
            or hashlib.sha256(path.read_bytes()).hexdigest() != MODEL_SHA256
        ):
            raise ValueError("FACE_MODEL_UNAVAILABLE")
        _models.face = cv2.FaceDetectorYN_create(
            str(path), "", (320, 320), 0.85, 0.3, 1000
        )
    return _models.face


def face_regions(image):
    # Four cheap local orientations retain sideways-face coverage without reflected fake borders.
    model = detector()
    height, width = image.shape[:2]
    mask = np.zeros((height, width), np.uint8)
    candidates = 0
    for turns in range(4):
        view = np.ascontiguousarray(np.rot90(image, turns))
        h, w = view.shape[:2]
        scale = min(320 / w, 320 / h)
        sw, sh = max(1, round(w * scale)), max(1, round(h * scale))
        left, top = (320 - sw) // 2, (320 - sh) // 2
        scan = np.zeros((320, 320, 3), np.uint8)
        scan[top : top + sh, left : left + sw] = cv2.resize(view, (sw, sh))
        _, faces = model.detect(scan)
        rotated_mask = np.rot90(mask, turns)
        for row in [] if faces is None else faces:
            row = np.asarray(row, dtype=float)
            if row.shape != (15,) or not np.isfinite(row).all() or row[14] < 0.85:
                continue
            x, y, bw, bh = (row[:4] - np.array([left, top, 0, 0])) / scale
            landmarks = (row[4:14].reshape(5, 2) - np.array([left, top])) / scale
            if bw < 8 or bh < 8 or not 0.45 <= bw / bh <= 1.8:
                continue
            if (
                np.any(landmarks[:, 0] < x - 0.1 * bw)
                or np.any(landmarks[:, 0] > x + 1.1 * bw)
                or np.any(landmarks[:, 1] < y - 0.1 * bh)
                or np.any(landmarks[:, 1] > y + 1.1 * bh)
            ):
                continue
            # Eyes/nose/mouth must occupy different face regions, not arbitrary repeated texture.
            if (
                abs(landmarks[0, 0] - landmarks[1, 0]) < 0.08 * bw
                or np.mean(landmarks[3:, 1]) < np.mean(landmarks[:2, 1]) + 0.1 * bh
            ):
                continue
            dx, dy = max(2, round(bw * 0.12)), max(2, round(bh * 0.12))
            x1, y1 = max(0, int(x) - dx), max(0, int(y) - dy)
            x2, y2 = (
                min(w, int(np.ceil(x + bw)) + dx),
                min(h, int(np.ceil(y + bh)) + dy),
            )
            if x2 <= x1 or y2 <= y1:
                continue
            rotated_mask[y1:y2, x1:x2] = 255
            candidates += 1
    return mask, {
        "candidates": candidates,
        "coverage": float(np.count_nonzero(mask)) / mask.size,
    }


def redact(image):
    if image is None or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("INVALID_PRIVATE_IMAGE")
    mask, metrics = face_regions(image)
    safe = image.copy()
    safe[mask != 0] = 96
    _models.last_metrics = metrics
    return safe


def privacy_metrics():
    return dict(getattr(_models, "last_metrics", {}))


def protected_jpeg(data):
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("INVALID_PRIVATE_IMAGE")
    ok, jpeg = cv2.imencode(".jpg", redact(image), [cv2.IMWRITE_JPEG_QUALITY, 70])
    if not ok:
        raise ValueError("REDACTION_ENCODING_FAILED")
    return jpeg.tobytes()


class PrivateVideoTrack(VideoStreamTrack):
    def __init__(self, source):
        super().__init__()
        self.source = source
        self.metrics = {
            "frames": 0,
            "privacy_ms": None,
            "mask_coverage": None,
            "candidates": None,
        }

    async def recv(self):
        frame = await self.source.recv()

        def convert():
            image = frame.to_ndarray(format="bgr24")
            h, w = image.shape[:2]
            if max(h, w) > 640:
                image = cv2.resize(
                    image,
                    (
                        max(1, round(w * 640 / max(h, w))),
                        max(1, round(h * 640 / max(h, w))),
                    ),
                )
            started = time.perf_counter()
            safe = redact(image)
            values = privacy_metrics()
            self.metrics.update(
                frames=self.metrics["frames"] + 1,
                privacy_ms=round((time.perf_counter() - started) * 1000, 1),
                mask_coverage=values.get("coverage"),
                candidates=values.get("candidates"),
            )
            out = VideoFrame.from_ndarray(safe, format="bgr24")
            out.pts = frame.pts
            out.time_base = frame.time_base
            return out

        return await asyncio.to_thread(convert)

    def stop(self):
        self.source.stop()
        super().stop()
