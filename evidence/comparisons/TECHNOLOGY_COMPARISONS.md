# Technology decisions, not fabricated benchmark results

| Choice | Realistic alternative | Why chosen for WorldOutLoud | Cost / limitation / comparison gate |
|---|---|---|---|
| Meta XR / MRUK camera + depth | Unity screen capture, generic WebCamTexture, ARCore | Official raw headset camera source, calibration/pose and Quest spatial APIs | Requires supported headset/OS and permissions. Screen casting cannot stand in for sensor capture. Compare original samples with integrated app. |
| YOLOv9t + Inference Engine | Cloud detector, SSD/MobileNet, training a custom model | Official compatible sample and small pretrained everyday-object model; avoids training burden | Actual Quest compilation/FPS/accuracy pending. Run same scenes/resolution before claiming speed or superiority. |
| WebRTC | RTSP, HLS, JPEG polling | Native encoded video and browser relay with SDP/ICE contract already tested using synthetic RTP | HLS segment delay and RTSP browser adaptation are design tradeoffs, not measured results here. Android encoder/thermal and LAN/NAT tests pending. Unity package deprecated. |
| Supabase Auth/Postgres/private Storage | SQLite, Firebase, custom PostgreSQL | Single persistent platform with identities, SQL relations, RLS and private images | Mandatory architecture; no local alternative/fallback. Upload/delete/cleanup code and mocks exist; actual disposable Auth/vector/RLS/private Storage/retention tests now pass; production cleanup remains disabled. See SUPABASE_VS_ALTERNATIVES.md. |
| OpenCV selector + CLAHE | Store all frames, fixed interval only, end-to-end learned selection | Explainable sharpness/novelty tests and low-cost contrast improvement, independent of YOLO | Synthetic selection comparison exists. Thresholds and real low-light/OCR improvements need held-out scenes. CLAHE cannot restore missing detail. |
| Tesseract EN+FR | Cloud OCR, EasyOCR, Gemini-only OCR | Local OCR without per-frame cloud charges and explicit language data | Installed local eng/fra data and actual 4/4 rendered-card outputs; tiny controlled set only. Test word/character error rates on the same bilingual signs. |

## Honest experiment design

For every alternative record identical inputs, hardware/OS, package/model hashes,
resolution, repeat count, warm-up, p50/p95 time, failures and storage/network cost.
Never compare a cloud vendor's published benchmark with our synthetic noise timing
as if they were the same experiment. No technology is declared universally best.

Current reproducible results: model schema/hash inspection, native geometry/freshness
checks, actual synthetic WebRTC transport/relay, selector versus save-all count,
frontend build and protocol tests. Physical-device alternatives and broad held-out quality comparisons remain NOT-RUN. Actual disposable cloud integration and local speech model results are recorded separately.

## Continued integration evidence

Voice uses Gemini Live exclusively. Earlier engine-specific setup and results are superseded by the current removal audit.


## Phone browser decision

Android phones reuse the responsive React dashboard with getUserMedia/WebRTC where camera publishing is required. Compared with a separate Camera2/CameraX app this avoids another install, build toolchain and UI, while preserving one backend/auth/media contract. Standard trusted HTTPS and browser permissions are required; physical browser behavior and professor acceptance remain pending. The Quest remains the only native target.
