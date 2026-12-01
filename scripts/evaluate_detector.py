"""Provisional image-level class agreement on three public OpenCV photographs.
Annotations are AI-assisted visual review, not independent human ground truth or mAP.
"""

import hashlib
import json
import time
from pathlib import Path

import cv2

from backend.services.vision.detection import OnnxDetector
from scripts.fetch_local_assets import fetch


def main():
    root = Path(
        "quest/WorldOutLoud/Assets/OfficialMeta/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model"
    )
    model = OnnxDetector(root / "yolov9onnx.onnx", root / "SentisYoloClasses.txt")
    samples = [
        ("fruits.jpg", {"orange"}),
        ("sudoku.png", set()),
        ("left01.jpg", {"person", "keyboard", "tvmonitor"}),
    ]
    hashes = [
        "9c031d80a1c52da5eca790db896baffec6a7e52bf786cdb7bbfca5c7f880e6a1",
        "3cd9ab173f7178c0a16bba9f867062b58b5d60918d5aeb8ced85cba0b24c353a",
        "9621899098adffa1440c8264606bb7be535ccfd9ad126ae8e0bd9b0c5a5b8676",
    ]
    Path("models/evaluation").mkdir(parents=True, exist_ok=True)
    for (name, _), digest in zip(samples, hashes):
        fetch(
            "https://raw.githubusercontent.com/opencv/opencv/4.11.0/samples/data/"
            + name,
            Path("models/evaluation") / name,
            digest,
        )
    results = []
    for threshold in (0.3, 0.45, 0.6, 0.8):
        tp = fp = fn = 0
        rows = []
        for name, expected in samples:
            path = Path("models/evaluation") / name
            image = cv2.imread(str(path))
            cpu = time.process_time()
            start = time.perf_counter()
            detected = model.detect(image, threshold)
            elapsed = time.perf_counter() - start
            cpu = time.process_time() - cpu
            actual = {obj["label"] for obj in detected}
            tp += len(expected & actual)
            fp += len(actual - expected)
            fn += len(expected - actual)
            rows.append(
                {
                    "sample": name,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "expected_classes": sorted(expected),
                    "predicted_classes": sorted(actual),
                    "false_positive_classes": sorted(actual - expected),
                    "missed_classes": sorted(expected - actual),
                    "inference_ms": round(elapsed * 1000, 2),
                    "cpu_ms": round(cpu * 1000, 2),
                    "cpu_percent_single_core_basis": round(100 * cpu / elapsed, 2),
                }
            )
        results.append(
            {
                "confidence_threshold": threshold,
                "class_presence_precision": tp / (tp + fp) if tp + fp else None,
                "class_presence_recall": tp / (tp + fn) if tp + fn else None,
                "samples": rows,
            }
        )
    report = {
        "kind": "real local YOLOv9t inference; provisional image-level agreement with AI-assisted visual annotations",
        "source": "https://github.com/opencv/opencv/tree/4.11.0/samples/data",
        "source_license": "OpenCV repository Apache-2.0; preserve upstream notices",
        "sample_count": 3,
        "thresholds": results,
        "limitations": [
            "not object-level boxes or mAP",
            "annotations need independent student review",
            "tiny public sample set not field accuracy",
            "person sample is published calibration imagery; no identity inference or new camera capture",
        ],
    }
    Path("evidence/test-results/detector-public-samples.json").write_text(
        json.dumps(report, indent=2)
    )
    print(
        json.dumps(
            {
                "samples": 3,
                "threshold_metrics": [
                    {
                        k: r[k]
                        for k in [
                            "confidence_threshold",
                            "class_presence_precision",
                            "class_presence_recall",
                        ]
                    }
                    for r in results
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
