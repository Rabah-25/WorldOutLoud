> Current pre-test verdict: **READY FOR PHYSICAL QUEST TESTING**. See [FINAL_PRETEST_READINESS.md](FINAL_PRETEST_READINESS.md) for the one-command startup/preflight,128Python regressions and current-frame/cleanup fixes. Physical acceptance remains NOT TESTED. Earlier measurements below are retained snapshots.

# Functional integration - 22 November 2026

This is the current integration report, following baseline `afe1df8` on `feature/final-offline-completion`. Work is on `feature/final-ai-network-integration`. Earlier release reports remain dated snapshots. Quest is the sole native application; Android phones use the same React browser/PWA dashboard.

## Generative vision

PASS actual image-conditioned generation using official llama.cpp b12608 and Qwen3-VL-2B-Instruct Q4_K_M plus its Q8 vision projector, Apache-2.0. Both weights passed upstream hashes. Two different sign numbers were read in EN/FR with no OCR hints; actual object answers used a detector-supported orange label. Refined run:2406ms load,6025.93-11916.66ms whole-answer latency,2886.42MiB peak model RAM,353.02% single-core CPU basis. Exact outputs and the initial less-constrained run are preserved. This is genuine generation, not a template or mocked provider; attribute accuracy and independent human language review remain unverified. See [method and limitations](GENERATIVE_VISION_AI.md) and `evidence/test-results/integrated-generative-vlm.json`. Supabase remains the only persistent memory. Real Gemini/Live remain BLOCKED on verified free-account eligibility; no unverified provider call was made.

Safety/distance/physical-location requests retain conservative evidence answers. Generated outputs carry provider/interpretation labels and citations. A detector-category vocabulary guard rejects unsupported categories but cannot prove every generated attribute; field hallucination/language quality remain acceptance gates.

## Voice and alerts

The existing Vosk -> authorized visual/session evidence -> selected provider -> Piper pipeline is bounded turn-based speech. Real synthesized EN/FR round trips passed with the evidence-only provider. Model-enabled round trips have a separate `integrated-vlm-pipeline.json` receipt. Neither proves physical microphone recognition, speaker audibility or full-duplex echo behavior. Real Gemini Live remains BLOCKED; authenticated WSS correctly returns LIVE_DISABLED without a provider call.

New voice work is canceled on replacement/stop. A real TCP cancellation regression exposed a BaseHTTP middleware disconnect issue; pure ASGI policy fixed it while preserving read-only controls and response security headers. Native PCM bounds/decode/drain/stop-generation checks actually executed inside Unity Editor. [Conversation details](GEMINI_LIVE_AND_LOCAL_FALLBACK.md).

Opt-in camera-view announcements support chair, bottle, backpack and laptop after two distinct confident current detections, with cooldowns and fresh received media. EN/FR contracts and replay/stale/stopped suppression passed. Synthetic native metadata is explicitly labelled; actual physical announcements remain NOT-RUN. [Alert limits](PROACTIVE_WARNINGS.md).

## Media and persistence

SOFTWARE-VERIFIED actual encoded changing media across separate client/backend processes, pause/stale/resume, two publisher sessions, viewer/publisher cleanup and owner isolation. Auth/Storage in that harness are contract fixtures. A separate real disposable Supabase test verified authentication, private reads, semantic/session memory and EN/FR chronology; 3 passed, 1 administrative sweep skipped. Production data/configuration were not changed.

PASS simultaneous actual local-model inference and media:4401.2ms generation request,28.86 receivedFPS during inference versus30.38FPS in the preceding2second window,31ms latest-frame age. This is one generated-pattern sample on one host, not controlled Quest performance or cross-network proof.

The temporary public HTTPS test passed actual DNS/TLS, disposable authentication, private APIs, authenticated WSS fallback, changing decoded320x240 pixels and host/host UDP DTLS with616 received frames. It took62.41seconds; that is whole-test duration, not video latency. The temporary tunnel/backend stopped afterward. This was same-computer media, not a physical Quest/hotspot/different-network test. [Transport evidence and startup](QUEST_WEBRTC_NETWORKING.md).

Real software pipeline using synthetic video, OCR, YOLO, face redaction, disposable private Storage/vector memory and Chrome passed. Its evidence-only run received30.15FPS; four latency samples measured8ms median/16ms p95. Wall108.47s, CPU223.83s (206.34% single-core basis), peak1728.56MiB. Concurrent downloads and small latency sample count prevent a controlled performance improvement claim. Model-enabled results are recorded separately.

## Build and regression

PASS122 Python tests,5 opt-in skips;26 JavaScript tests;25 Quest core checks;11 C# syntax files; React production build; credential scan. PASS actual Chrome at five widths, six views, EN/FR, axe/keyboard/reduced-motion and fixture account/memory/answer/logout flows. Physical phone permissions and camera/audio remain NOT-RUN. OSV checked68 installed/declared Python package versions with0 findings; npm audit0 vulnerabilities. Advisory coverage is not a binary/exploit audit.

PASS actual Unity6000.3.0f1 ARM64 IL2CPP Android build. Candidate:

`quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-Integrated-20261121-230622.apk`

Source `69766abebcdd7f54aca69e0b764c7cb2c6ce8806`;99,121,872bytes; SHA-256 `9902c0f744eddc95a7c33ab9af4f4272f5b92e30d3253725c1373ce6ea1af871`. Package `org.worldoutloud.quest`; valid original signer `47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5`. Decoded credential scan passed. All preceding APKs preserved. Build did not install or replace anything on the headset. No ADB/device operations were performed during this integration task. [Actual artifact receipt](../evidence/test-results/release-quest-apk.json).

## Deployment and remaining gates

Permanent dashboard: https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev . Public HTTPS/root/config returned200; its production configuration remains read-only and correctly reports processing unavailable without FastAPI. No new production deployment or project switch was performed. The laptop remains required for processing; researched Free offers do not establish a compatible authorized always-on Python/UDP/VLM host. [Hosting analysis and official sources](BACKEND_HOSTING_STATUS.md).

No new paid resources, billing changes, provider calls with unverified free eligibility, production writes, separate phone APKs or headset OS/settings modifications. [Remaining hardware acceptance](REMAINING_HARDWARE_ACCEPTANCE.md) is intentionally NOT-RUN/APPROVAL-PENDING. No owner controller interaction is required during this autonomous run.

Start the isolated disposable demo from the project root after verified assets exist:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start-worldoutloud-demo.ps1 -SkipDeviceDiscovery -TemporaryTunnel -LocalVision -Account B
```

Ctrl+C stops only launcher-owned model/backend/tunnel processes. Use the dynamically verified URL, not an expired Quick Tunnel link. Do not install the new APK until the owner separately approves normal data-preserving update of only WorldOutLoud.

## Final integrated result

PASS actual complete model-enabled pipeline: encoded synthetic RTP, selected OCR/YOLO/private disposable Storage, embeddings/semantic/session recall, typed EN/FR generation, Vosk -> Qwen -> Piper EN/FR and actual Chrome video/AI/history/settings. Typed responses7298.54/8524.11ms; speech9279.31/10081.17ms with2.61/3.15seconds output. Browser API response200/local-vlm; three distinct rendered640x360samples in1865ms. No microphone, audible playback, sustained640x360FPS or physical-device performance is inferred.

The run took96.59seconds:29.55incomingFPS,26software loopback latency samples (31ms median/47ms p95),202.03Python CPU seconds and1734.36MiB peak Python working set. The model's separate peak was2886.42MiB; this is not a measured combined system peak. Receipts: integrated-vlm-pipeline.json and integrated-vlm-browser.json. Initial failures and fixes remain preserved in the same evidence directory and are explained in GENERATIVE_VISION_AI.md.

AccountA has200rows at the unchanged application cap. AccountB was used successfully; both demo launchers accept explicit `-Account B`, preserving defaultA and private configuration. No quota increase, account mutation or project-wide deletion. The selected account must also be used in Quest/dashboard; the launcher labels its account-specific monitor.

Graphify produced a local partial structural map (1539nodes,122communities, zero provider tokens); some SQL/script syntax is unsupported. Generated HTML/JSON remain ignored locally. ECC verification and Ponytail guided focused fixes. Static Python type/lint/coverage tools are not installed/configured, so those checks are NOT-RUN. Actual Unity compilation, available regressions, advisory/security scans and diff review are separate evidence. No unrelated plugins/services or paid features were activated.

Authored backend/media and explicit-account launcher source: `d6df6ce`. Later release commits record documentation/evidence. Actual APK source remains `69766ab`; normalized Quest input hashes were rechecked against the current working tree with zero mismatches. New integration PR targets `feature/final-offline-completion` in draft; earlier PRs remain unchanged. Local Graphify HTML is ignored, not a public deployment. Final source bundle/receipt are stored outside the repository alongside the existing encrypted private backup; models/APKs/private files are excluded from the Git bundle.
