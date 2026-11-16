# Verification boundaries

The current execution record is [FINAL_INTEGRATION.md](FINAL_INTEGRATION.md).
Machine-readable outputs and sanitized logs live in root evidence/.

`python -m scripts.collect_evidence` runs Python tests, eleven native core checks,
C# syntax parsing, JavaScript tests, production build, synthetic frame evaluation,
pinned model inspection, secret scan, Python compilation and SQL grammar parsing.
The three live cloud tests are skipped by default; the separate authorized runner
executes them against a disposable project. Syntax checks are not Unity API builds.

Real disposable Supabase tests passed: Auth, normalized vectors, semantic/hybrid
retrieval, owner isolation, private images, invalid requests, expiry and actual
retention bytes/metadata deletion. A real expired signed JWT was rejected. Production
was not the destructive target. See CLOUD_TESTING.md for guards and reproduction.

Real models ran locally: OpenCV YOLOv9t, Tesseract eng/fra, multilingual MiniLM,
Vosk and Piper. Actual encoded synthetic WebRTC reached real cloud persistence and
retrieval. Synthetic speech reached real STT, evidence answers, TTS and cloud Q&A.
These are not physical-device results, broad accuracy results or human feedback.

Actual isolated browser screenshots in EN/FR at 390px show rendering without
horizontal overflow. Browser/worklet unit tests cover cancellation and permission
failure; physical microphone/speaker/camera and PWA installation are NOT-RUN.

Unity Hub and ADB are installed. No device is attached. Unity Editor/Android modules
and activated license are unavailable; no Unity compile or APK. Gemini catalog
HTTP 200 is metadata only; no free entitlement or generation proven. Native Quest,
Android hardware, Live recovery/echo and human accessibility trials remain blocked.

The old historical logs/screenshots are retained with provenance. New measurements
do not retroactively validate earlier mock tests or unexecuted hardware paths.

## Native build update ? 2026-11-16

Unity Android compilation and an actual ARM64 IL2CPP APK now passed. The original
Meta scenes passed script validation and the converted model ran on a synthetic
CPU tensor. Physical Quest tests remain NOT-RUN. The dated
[build report](QUEST_BUILD_20261116.md) and quest-apk-20261116.json supersede
earlier toolchain/APK blockers; they do not establish camera, depth, GPU or audio
runtime success.
