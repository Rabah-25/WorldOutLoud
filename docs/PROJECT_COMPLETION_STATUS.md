# Recovery verification checklist · 21 November 2026

| Component | Status | Evidence and limit |
|---|---|---|
| Tracked recovery / preserved local artifacts | PASS | Original clean feature HEAD verified against GitHub. No destruction or recovery from a fictitious deletion. See [inventory](RECOVERY_REPORT.md). |
| Quest package from laptop | PASS | Verified `org.worldoutloud.quest`, ARM64, signature and hash. [APK manifest](QUEST_APK_RECOVERY_AND_BUILD.md). |
| New Unity Android player | FAIL | Both attempts reached build preprocessing, then unsupported target and missing entitlement. Editor scripts compiled; no new Quest APK. |
| Quest USB / permissions / camera / controller login / labels / depth / speaker / RTP | BLOCKED | USB device list empty twice. No device commands or settings changes beyond host-side discovery. Historical Nov 17 capture is not a new device result. |
| Backend regression | PASS | 75 Python tests, 3 opt-in cloud cases skipped in ordinary run. Separate disposable run: 2 passed, 1 administrative cleanup deliberately skipped. 23 JavaScript tests; 20 .NET core checks; C#9 syntax 10 files, zero errors. |
| Bilingual synthetic processing chain | PASS | [Pipeline measurements](../evidence/test-results/recovery-disposable-pipeline.json): 127 frames received at save snapshot, one useful image saved, 29.89 FPS in timed loopback interval, median/p95 matching RTP latency 31/47 ms. Local OCR 75 ms, detector 126 ms. Supabase returned the selected sign via a French query, Q&A persisted, Piper/Vosk round trips 3.21 s EN / 3.51 s FR. No microphone or human accuracy claim. |
| Privacy | PASS for fixtures | [Measured sample](../evidence/test-results/recovery-redaction.json): original, two faces, small, partly clipped and sideways centres masked in decoded JPEG. Missing model, errors and bounded masking tested. [Residual risks](SESSION_MEMORY_AND_PRIVACY.md). No perfect recall claim. |
| RLS, semantic and session memory | PASS | Two real disposable accounts, actual private storage, owner/time/session filters, account-wide vectors and bounded session semantic search; no admin expiration or production writes. [Cloud checks](../evidence/test-results/recovery-disposable-semantic-cloud.json). |
| Dashboard | PASS for desktop browser/emulations | Production build; six signed-out views at five widths, EN/FR, axe checks and synthetic credential/memory interactions. Public production `/api/config` still reports read-only and no processing. No recovery changes deployed. |
| Laptop/hotspot | PASS loopback; BLOCKED physical | Actual disposable startup, anonymous denial and shutdown verified. Wi-Fi Direct interfaces had link-local addresses. No physical hotspot, cross-network media or headset TLS result. [Procedure](LAPTOP_HOTSPOT_DEMO.md). |
| Independent phone APK | PASS build; NOT-RUN phone | Hybrid Java host of real WebRTC dashboard publisher, restricted to operator-selected HTTPS origin, standard OS permission prompts; signed package `org.worldoutloud.phone`. Not CameraX or a physically verified phone. Professor acceptance unconfirmed. |
| Gemini Live / proper hardware audio | NOT-RUN | No new compatible zero-cost model/entitlement verification or live generation. No paid API usage. Use local EN/FR speech fallback. |
| Physical demonstration / human feedback | BLOCKED | Requires authorized devices, trusted backend and consenting user. [Presentation](FINAL_PRESENTATION_DEMO.md) distinguishes live media from synthetic evidence. |

Reproduce: start with `README.md` regression commands. Use `scripts/run_disposable_checks.py --environment PATH_TO_DISPOSABLE_ENV` for live, guarded tests; add `--pipeline` for the synthetic chain. Local checkout retains private models and data; [model checksums](../evidence/test-results/recovery-model-hashes.json) identify the tested assets. No production migration, policy change, firmware operation, database export or paid service was used.

Follow-up 21 November: authorized Quest USB and existing app startup now verified. Fresh player build still fails; see [build diagnosis](QUEST_BUILD_FIX.md), [device operations](QUEST_DEVICE_VERIFICATION.md) and [new tests](END_TO_END_TEST_RESULTS.md). Earlier BLOCKED/FAIL rows are historical until explicitly superseded.

Current entitlement follow-up: Unity Personal now resolves in both direct interactive and batch Editor through Hub client 1.19.0. Full new Quest ARM64 IL2CPP APK build PASS with original preserved; see QUEST_BUILD_FIX.md. No app replacement or fresh physical camera/streaming PASS.
