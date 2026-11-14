# Dependency and model provenance

Official sample commit: 3baac1a1a53aa00af3f639425914f14238a97f84.
Sample manifest: MRUK 85.0.0, Inference Engine 2.2.1, OpenXR 1.15.1.
Original sample editor: 6000.0.66f2; application editor: 6000.3.0f1 due to WebRTC.

MRUK 85 source tarball integrity (verified package metadata):
`sha512-tCjCrkJmnuF/ujwXFfwHhCgHwPHxumbSlUWTxeT6fBkl9nckiBoSNih9ypye1eIXap6ZEAY71LNuSwud917b9A==`.

| Artifact | SHA256 | Bytes |
|---|---|---:|
| yolov9onnx.onnx | 189ed26d273423b02243ce7f0a7795acc7da8049f879f8b73a0684d25d1138fd | 8331824 |
| yolov9sentis.sentis | cc25e14d60a90efeddaeedcc5a666c342345e722b281a3f6e73c692adb796b21 | 2365288 |

ONNX checker passed; input [1,3,640,640], output [1,84,8400], 2,001,840 initializer
elements. Meta's tutorial identifies YOLOv9t; sparse ONNX metadata alone does not.
The native detector uses the converted three-output .sentis model, not the raw ONNX
output. Raw ONNX verification does not validate the Unity serialized model runtime.

No weights were trained. Bootstrap retains official source/license notices. The
model directory is identified as MIT by upstream; SDK assets have their own Meta
terms. WorldOutLoud code is AI-assisted and follows the official public API pattern;
students must review and explain modifications. Backend Ultralytics is a separate
optional detector with its own license; it is not evidence of native YOLO execution.
