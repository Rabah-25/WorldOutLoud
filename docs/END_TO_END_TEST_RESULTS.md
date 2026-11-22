> Current integration (22 November 2026): [functional completion](FINAL_FUNCTIONAL_COMPLETION.md) supersedes the dated release snapshot below. PASS122 Python/26 JavaScript/25 Quest core checks, actual Unity ARM64 build, signed Integrated APK; physical acceptance remains pending. Real model results are tracked separately from evidence-only and mocked-provider tests.

> Current final verification (21 November 2026): [release report](FINAL_RELEASE_REPORT.md) and [complete requirements matrix](FINAL_REQUIREMENTS_MATRIX.md) supersede earlier snapshots below. Final hardware acceptance is pending; historical success does not verify the new APK.

Final contracts:101 passed/5 opt-in skipped;25 JavaScript tests;25 native core checks;11 C# syntax files; actual Unity Android build and React build PASS. Separate disposable runs3 passed/1 skipped, including real scoped purge in its opt-in run. Public HTTPS authenticated host/host RTP and actual Chrome changing-video playback PASS. Provider generation and physical headset/phone/cross-network media remain untested. Full measurements and skip explanations are in FINAL_RELEASE_REPORT.md.

# Latest software-only verification - 21 November 2026

This section supersedes the historical counts/build blockers below. **86 Python passed/3 opt-in skips;25 JavaScript passed;25 pure Quest core checks;11 C# source files zero syntax errors; actual Unity ARM64 IL2CPP build PASS; phone browser is the only mobile target (optional PWA).** Backend/dashboard/Quest tests were preserved; tests exclusive to the withdrawn phone target were removed with that application. Initial verifier accidentally collected ignored temporary directories; restricting discovery to `tests/` fixed the collection failure. Final wrapper reports actual exit codes in `tmp/verify-20261121-183251/results.json`.

Real disposable execution:2 cloud tests passed/1 administrative cleanup skipped. Real synthetic RTP over actual uvicorn TCP and Chrome viewer, changing640x360 pixels, ONNX object result, Tesseract, privacy-safe saved observations, embeddings/session memory, EN/FR typed and Vosk/Piper roundtrips all PASS. [Actual results](../evidence/test-results/offline-software-demo.json), [browser](../evidence/archive/unagreed-local-provider/test-results/offline-browser.json), [build metadata](../evidence/test-results/offline-build-artifacts.json), [sanitized logs](../evidence/logs/offline-python-contracts.txt), [full report](FINAL_OFFLINE_INTEGRATION_REPORT.md).

Decoded redaction fixture:6 variants passed; profile/mirror box transforms separately tested. Public HTTPS test BLOCKED by DNS before negotiation; owned test processes stopped. Physical Quest/phone input, current native keyboard behavior, measured depth, genuine microphone/speaker, hotspot and cross-network media NOT-RUN. Real Gemini provider access BLOCKED. No installation or headset commands this task. Do not follow older requests below to reactivate licensing or perform physical interaction during this run.

---

# End-to-end follow-up — 21 November 2026

| Check | Actual result |
|---|---|
| Python | PASS 75; 3 explicit opt-in cases skipped |
| JavaScript | PASS 23 |
| Dashboard production build | PASS; initial sandbox file denial resolved by approved host build |
| Native core / syntax | PASS 20 core checks; C#9 10 files zero errors; Unity APIs validated by actual editor import separately |
| Disposable backend smoke | PASS real startup, dashboard and anonymous private-route denial; child stopped |
| Synthetic RTP/OCR/YOLO/memory/speech | PASS real encoded generated-sign frames and disposable Supabase; EN/FR typed and Vosk/Piper answers; no Gemini calls |
| Unity | Superseded by current PASS: licensed player build exit 0; valid ARM64 IL2CPP APK created; see QUEST_BUILD_FIX.md |
| Quest | PASS authorized USB, existing signed package and startup; fresh camera/inference/depth/audio pending user action |
| Hotspot / real RTP viewer | BLOCKED: hotspot not established, no current verified backend URL configured on device; no public media test |
| Gemini Live | NOT-RUN; legitimate zero-cost compatible model entitlement not confirmed |

Fresh synthetic metrics in `evidence/test-results/quest-followup-synthetic-pipeline.json`: received 29.61 FPS; EN/FR synthesized speech roundtrip about 4.08/4.28 seconds. The six loopback latency samples have coarse timing (reported median zero); do not use them as physical camera or network latency benchmarks. Source is a rendered sign, speech input is synthesized. No human microphone, room, object, distance or navigation accuracy claim.

Remaining user actions: verify active Unity Personal in Hub; press A in the already launched Quest's local mode and report real FPS/labels. Keep the app open. Do not change headset settings. After a trusted disposable HTTPS endpoint and consented real publisher exist, check changing viewer frames and counters before marking WebRTC PASS.


## Entitlement follow-up

Owner-confirmed Personal remains present. Hub doctor verified session and IPC; direct interactive and batch Editor now resolve Personal using Hub's 1.19.0 client, compared with the failed earlier 1.17.4 client. No license/account reset. See QUEST_BUILD_FIX.md for the distinction between a direct interactive launch and the Hub UI launch that refused an unregistered project.

Latest retrieved Quest operational file is stale: timestamp November 18, filesystem modification November 19, whereas read-only device date is November 21. App process exists, but zero camera/inference counters from that file cannot prove a fresh test or current failure. No application replacement, settings change or fabricated new camera measurement. Actual local capture remains awaiting normal in-app interaction and changing counters.

Current entitlement follow-up result: full Quest build PASS, valid signed APK `quest/WorldOutLoud/Builds/Recovery/WorldOutLoud-20261121-163047.apk` (74,351,924 bytes). Same signing certificate as the original. No app installed; physical camera, depth, actual Quest RTP and viewer tests remain unverified. Original APK preserved.
