# Component delivery report ? 2026-11-15

| Component | Implemented | Compiled / automated | Actual provider or device |
|---|---|---|---|
| Quest PCA, YOLOv9t, depth, continuous video | Official pinned Unity integration and scene/build generator | Native core compiled; source syntax and model checks PASS | Unity API build, APK and Quest NOT-RUN |
| Quest voice/session recovery | PCM/audio, context, cancellation, reconnect isolation | Protocol mocks; native syntax PASS | Headset mic/speaker, echo and Live NOT-RUN |
| Backend vision and useful-frame selection | OpenCV novelty/sharpness, OCR, CPU YOLO | Real model runs, orientation/selector regressions PASS | Synthetic encoded RTP integration PASS; physical source NOT-RUN |
| Multimedia memory | Private images, metadata, Q&A, FTS and normalized vector hybrid | Contract tests plus actual SQL execution PASS | Real disposable Auth/vector/RLS/private Storage PASS |
| Retention | Durable jobs, byte deletion, metadata finalize, retry/orphans | Mocks plus real cloud tests PASS | Actual disposable byte/metadata deletion PASS; production disabled |
| Evidence answers | EN/FR current/history intents, freshness, uncertainty | Python regressions and real cloud Q&A PASS | No broad human correctness study |
| Local speech | Worklet PCM, Vosk/Piper, Stop/cancellation | JS tests; actual EN/FR model round trips PASS | Synthesized input/output only; physical audio NOT-RUN |
| Gemini regular/Live | Auth proxy, evidence/tool context, interruption/recovery source | Python protocol mocks PASS | Catalog HTTP 200 only; no generation/Live entitlement proof |
| Mobile dashboard/PWA | EN/FR installable frontend, camera/speech consent | Production build, JS and actual 390px renders PASS | No phone attached, no APK or physical PWA trial |
| Evidence/academic delivery | Reports, logs, public-image and synthetic experiments | Reproducible harness and credential checks | No fabricated participants/hardware outcomes |

Unity Hub 3.22.6 and ADB 37.0.1 are installed. Editor/license/Android build modules
remain unavailable and no devices are attached. Compilation of isolated geometry
is not compilation against Unity packages. Models.list is not Gemini generation.

The original production project and existing data remain preserved; destructive
cloud tests targeted a separately authorized Free project. See FINAL_INTEGRATION.md,
CLOUD_TESTING.md and TEST_MATRIX.csv for exact commands and limitations.
