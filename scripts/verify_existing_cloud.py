"""Bounded, read-only check of existing cloud observations; no cleanup or writes."""

import asyncio
import hashlib
import json
import time
from pathlib import Path

import cv2
import httpx
import numpy as np
from dotenv import load_dotenv

from backend.repositories.supabase_repository import Config
from backend.services.memory.cleanup import cleanup_secret_key
from backend.services.vision.detection import OnnxDetector


async def main():
    load_dotenv()
    config = Config.environment()
    headers = {"apikey": cleanup_secret_key()}
    model = Path(
        "quest/WorldOutLoud/Assets/OfficialMeta/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model"
    )
    detector = OnnxDetector(model / "yolov9onnx.onnx", model / "SentisYoloClasses.txt")
    report = {
        "kind": "bounded real cloud read and existing-camera-image inference; no writes/deletes",
        "auth_mode": "server secret apikey; does not verify user JWT or RLS isolation",
        "model_sha256": hashlib.sha256(
            (model / "yolov9onnx.onnx").read_bytes()
        ).hexdigest(),
        "samples": [],
    }
    async with httpx.AsyncClient(timeout=20) as client:
        start = time.perf_counter()
        response = await client.get(
            config.url + "/rest/v1/observations",
            headers=headers,
            params={
                "select": "image_path,status",
                "status": "eq.ready",
                "order": "timestamp.desc",
                "limit": 3,
            },
        )
        response.raise_for_status()
        report["query_ms"] = round((time.perf_counter() - start) * 1000, 2)
        for row in response.json():
            start = time.perf_counter()
            image = await client.get(
                config.url
                + "/storage/v1/object/authenticated/observations/"
                + row["image_path"],
                headers=headers,
            )
            image.raise_for_status()
            picture = cv2.imdecode(np.frombuffer(image.content, np.uint8), 1)
            assert picture is not None
            download_ms = (time.perf_counter() - start) * 1000
            start = time.perf_counter()
            objects = detector.detect(picture)
            report["samples"].append(
                {
                    "storage_bytes": len(image.content),
                    "width": picture.shape[1],
                    "height": picture.shape[0],
                    "storage_read_ms": round(download_ms, 2),
                    "inference_ms": round((time.perf_counter() - start) * 1000, 2),
                    "detection_count": len(objects),
                    "labels": sorted(set(o["label"] for o in objects)),
                }
            )
    report["checked_matching_images"] = len(report["samples"])
    target = Path("evidence/test-results/real-cloud-read-inference.json")
    target.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
