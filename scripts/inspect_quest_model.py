"""Validate pinned official YOLOv9t ONNX, independently of Unity execution."""

import hashlib
import json
from pathlib import Path

import onnx


def main():
    path = Path(
        "quest/WorldOutLoud/Assets/OfficialMeta/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model/yolov9onnx.onnx"
    )
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == "189ed26d273423b02243ce7f0a7795acc7da8049f879f8b73a0684d25d1138fd"
    model = onnx.load(str(path))
    onnx.checker.check_model(model)
    shape = lambda value: [d.dim_value for d in value.type.tensor_type.shape.dim]
    assert shape(model.graph.input[0]) == [1, 3, 640, 640]
    assert shape(model.graph.output[0]) == [1, 84, 8400]
    result = {
        "source_revision": "3baac1a1a53aa00af3f639425914f14238a97f84",
        "model_sha256": digest,
        "onnx_checker": "PASS",
        "input": shape(model.graph.input[0]),
        "output": shape(model.graph.output[0]),
        "bytes": path.stat().st_size,
        "unity_execution": "NOT-RUN",
        "architecture_source": "Meta official Inference Engine tutorial identifies YOLOv9t",
    }
    target = Path("evidence/experiments/model-inspection.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
