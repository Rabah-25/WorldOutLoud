# WorldOutLoud presentation audit - 25 November 2026

Status: **PARTIALLY READY**. Software repair, Unity compilation, signed ARM64 APK creation and data-preserving installation passed. Post-repair physical camera/labels/depth/video/voice acceptance has NOT passed. No simulated result below establishes headset performance.

## Preserved real session

Before restarting owned services, preserved backend/tunnel logs, application diagnostics and private configuration under ignored `tmp/physical-session-preserved-20261124-202520`. Logs show authenticated Quest publishing, first actual 960x720 RTP frame, and an authenticated web viewer. Owner independently reported production login, camera observations in Visual Memory, spoken replies and some browser video. These establish activity, not smoothness or answer accuracy. No private images, tokens or transcripts were exported to Git.

A device snapshot recorded 128 completed GPU inferences and a last inference time of 402.56 ms; results exceeded the 350 ms freshness cutoff. Labels and depth accuracy were not established. The owner's screenshot is unavailable in this workspace; its described grey rectangles have not been visually inspected.

## Seven reported problems: evidence and repair

| Problem | Confirmed source finding and change | Acceptance limit |
|---|---|---|
| Overview zero despite saved observations | Logout removed owner state/counters and closed every same-owner peer. Keep state; close only the signing-out token's peers. Separate process-lifetime RTP counts from exact persistent owner observation count. | Cannot prove which reset occurred in the owner's historical screenshot; backend restart also resets RTP counters legitimately. |
| Dashboard stale | Refresh effect did not consistently refresh current filtered results. Immediate, non-overlapping bounded polling with cancellation, filters and visibility recovery now refreshes status/history/memory. | Real Chromium authored API fixtures pass; new production captures not tested. |
| Inconsistent pages | Historical memory and active transport used overlapping indicators. New pipeline namespaces separate capture, RTP, processing, storage, voice and viewer freshness. Same SPA video element survives route changes. | Browser decoded FPS is measured when a viewer is active; absent data remains unknown. |
| Grey rectangles | Old privacy used six Haar scans, expanded masks and solid pixel replacement. New hash-pinned local YuNet validates score, landmarks and boxes; four orientations and smaller margins retain fail-closed masking. Shared private relay avoids repeating detection per viewer. | Owner-specific false positives vs codec damage remain unconfirmed without screenshot. Privacy is retained, not disabled. |
| Live cannot see | App-private image sharing was OFF. Fresh frame cache now updates independently of slow storage/OCR; visual tool reports consent/missing/stale/blurry/image-budget state and sends an actual redacted JPEG when authorized. | Owner opted into one short test; no new authenticated session arrived. Sharing restored OFF afterward. No post-repair grounded response claimed. |
| Slow speech | Native network work moved off Unity main thread; microphone chunks 40 ms, queue four chunks/drop oldest, playback bounded to six seconds. Removed ambient-level playback clearing; provider interruption retained. Live uses documented VAD and brief output budget. | No physical before/after speech latency. Server last-voice-to-first-audio is only a proxy, not time to audible playback. |
| Laggy video | Shared privacy track/unbuffered relay, independent fresh-frame cache, native 640x480 streaming texture and bounded inference scheduling reduce duplicated CPU and main-thread waits. | Synthetic encoded RTP passed; no post-repair physical FPS/jitter/lag comparison. HTTPS does not relay WebRTC UDP. |

## Component inventory and review boundaries

- Quest: `QuestSession`, `QuestAuth`, `QuestStreamer`, `QuestConversation`, `QuestCamera`, detector/depth contracts and Editor build checks. Native keyboard preserved. Camera permissions use ordinary dialogs. Queue/cancellation and lifecycle checks pass; thermals, real labels/depth calibration, native keyboard retest and long concurrent operation need owner tests.
- FastAPI: `backend/app.py`, auth/repository, RTC transport/statistics, processing, voice WebSocket, quota policy, privacy. Per-token peer ownership, JWT/RLS scope and separate persistent/live metrics covered by contract tests. No production destructive security test performed.
- Vision: YOLO/OCR/sharpness/novelty remain separate from storage selection. `processed` counts completed selected vision passes; selector checks/skips/errors reported separately. English/French OCR and existing model tests retained. YuNet asset is local and ignored, with explicit setup and SHA validation.
- Gemini: selected models remain `gemini-3.5-flash-lite` and `gemini-3.8-live`. Private account eligibility expires normally; unknown Live daily/concurrency limits are not invented. No new real provider test of the updated VAD or current physical scene occurred in this repair. Earlier real EN/FR provider results remain historical evidence, distinct from mocks and physical acceptance.
- Supabase: launcher pins existing production project against the local linked-project reference, validates public Auth settings, strips administrative credentials from the backend child, disables cleanup and uses existing account JWT/RLS. No schema/user/policy change or production record deletion. No new production observations were created during the repaired test session; owner count is reported only if an authenticated query succeeds.
- React: Overview, Live Vision, Visual Memory, Assistant, History and Settings retain shared SPA state. Inline login errors, filtered auto-refresh and video DOM preservation checked in actual Chromium with authored API fixtures at 390/768/1280 px. This is not production-account or physical-phone acceptance.
- Networking/startup: real local FastAPI plus free temporary trusted HTTPS, instance/project matching and anonymous API denial. Launcher-owned stop-file shuts down actual Windows Python child, avoiding orphan listeners. No permanent cloud FastAPI, TURN purchase, firewall weakening or TLS bypass.
- Privacy/security: raw camera video reaches the consented laptop; redaction applies before storage, viewer output and Gemini image submission. No face recognition. Missed tiny/occluded/profile faces and private OCR text remain risks. No claim of perfect anonymity or safe navigation.
- Maintenance: all active automated suites, dependency consistency and credential scan executed. No separate native phone application introduced. Mobile browser remains the phone target; academic browser-camera approval remains outstanding where applicable.

This is a scoped source and regression audit, not proof that every possible runtime path or performance/security property has passed.

## Measured evidence

Local CPU privacy benchmark (authored objects and public-domain NASA fixture): face-free monitor/chair median 62.45 -> 17.82 ms, both zero masks; astronaut 222.70 -> 18.64 ms, mask coverage 9.77% -> 5.99%. All four rotations detected one fixture face. These are controlled fixture results, not owner-room accuracy. See `evidence/test-results/privacy-repair-benchmark.json`.

Separate-process actual encoded synthetic RTP test: PASS, 7.38 seconds, authenticated viewer, pause/resume, republish, publisher/viewer shutdown and unauthorized rejection. `integrated-process-rtc.json` explicitly remains synthetic.

Full regression: 175 Python passed, six skipped, three warnings; 26 JavaScript passed; 25 Quest core checks; C# syntax 11 files, zero errors; React production build PASS; pip dependency check PASS; private credential scan PASS. Unity separately compiled real ARM64 IL2CPP and built the APK. Skipped/provider/hardware tests are not counted as passed.

## APK and device operations

New artifact: `quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-Integrated-20261124-205056.apk`.
SHA256: `7d6ba9f7479c6a2ff54bc2397ed2eca4245f1aa63416964cdc4a2ac05f40a923`.
Package `org.worldoutloud.quest`, version 0.1/code 1. Certificate SHA256 `47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5` matches previous installed application.

Verified authorized Quest 3S serial 340YC20G7L00MF. Normal `adb install -r` succeeded; read-back APK hash matches. First install time/app identity unchanged. Preserved previous APKs and backups. Updated only app-private URL, voice flag and explicitly consented test-image flag, normally launched/stopped this app and read diagnostics. No app-data clearing/uninstall, firmware/bootloader/partition/Meta app modification, privileged commands, settings changes or certificate installation performed.

Latest diagnostic 25 November 13:35:10 UTC: app stopped, GPUCompute ready, render 72.09 FPS, zero captured frames/inferences, HTTPS DNS failure (`Cannot resolve destination host`). No repaired-session authenticated owner state appeared in server metrics. This does not establish camera failure: capture was not active. Image-sharing consent restored OFF and temporary owned services stopped. No longer advertise the expired temporary link.

## Remaining acceptance and startup

Run from the permanent project directory:

```powershell
.\scripts\start-worldoutloud-live.ps1
```

Before a new session, renew legitimate expired Gemini eligibility evidence through the existing documented procedure if required; never edit timestamps to bypass checks. Setup privacy assets explicitly with `.venv\Scripts\python.exe -m scripts.fetch_privacy_assets`. Launcher verifies engines, memory, ports, project identity, eligibility, trusted HTTPS and backend instance. First startup may take approximately a minute for public DNS/TLS; the URL is ready only after VERIFIED HTTPS prints. Temporary URLs can expire and require a fresh app-private URL, not headset settings changes.

Next owner test: same real account in browser and Quest; online mode, X; native email Next/password Done; explicit image opt-in for nonpersonal sign/chair; Watch Live; EN/FR scene/sign/follow-up and recall; stop B. Measure new RTP/capture counters, decoded FPS, frame age, privacy coverage, queue/drop metrics and first-response proxy. Confirm actual audible playback and quality separately. Depth, reconnect, longer concurrent operation and different-network ICE remain pending. No guaranteed free cross-network TURN relay is claimed.

Git: `feature/final-ai-network-integration`, PR #5 must remain draft. Exact final commit is the commit containing this report (see `git log -1`); do not treat earlier binary source commit as later documentation revision.

## Hardware automation follow-up - 25 November

Added [real-device test runner](QUEST_HARDWARE_TEST_RUNNER.md). Executed USB/APK verification and local monitoring on the actual connected Quest. Five fresh samples, zero frame-count delta: camera acceptance BLOCKED. Real backend startup was blocked by the unchanged 3 GiB available-memory guard. No production password requested, no synthetic physical evidence, no image sharing or new installation. Regression now 177 Python passed / six skipped. Real dashboard observer added but not executed without a fresh backend.
