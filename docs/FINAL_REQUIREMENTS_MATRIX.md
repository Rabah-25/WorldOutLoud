> Current integration (22 November 2026): [functional completion](FINAL_FUNCTIONAL_COMPLETION.md) supersedes the dated release snapshot below. PASS122 Python/26 JavaScript/25 Quest core checks, actual Unity ARM64 build, signed Integrated APK; physical acceptance remains pending. Real model results are tracked separately from evidence-only and mocked-provider tests.

# Final requirements matrix - 21 November 2026

PASS means executed against the stated real component; SOFTWARE-VERIFIED means executed software with physical acceptance pending. BLOCKED identifies a prerequisite; NOT-RUN is unexecuted; APPROVAL-PENDING needs authorization. No completion percentage is implied. Final report links the actual build/hash and test evidence.

| Requirement | Implementation / coverage | Evidence and status | Remaining action |
|---|---|---|---|
| Exactly one native target | quest/WorldOutLoud; tests/architecture.test.js, tests/tests_target_guard.py | PASS architecture guard; phone code removed in Git history, no active phone target | Keep browser-only phone scope |
| Official Quest capture / consent | QuestCamera.cs, QuestSession.cs, Android manifest and pinned Meta assets | SOFTWARE-VERIFIED Unity build; historical camera Nov17 is not new acceptance | APPROVAL-PENDING update; NOT-RUN fresh final camera/orientation/stop/restart |
| YOLO / calibration / freshness | QuestDetector.cs, DetectionMath.cs, observation contracts, Quest core checks | PASS 25 core contracts, official ONNX hash/schema; final GPU execution NOT-RUN | Real labels/confidence/FPS with consented objects |
| Depth projection / invalid data | QuestDetector.cs and geometry/freshness contracts | SOFTWARE-VERIFIED native source; physical distance error NOT-RUN | Tape-reference depth at several ranges/angles |
| Native keyboard and auth | QuestAuth.cs; QuestLoginEditor.java; QuestSession.cs | SOFTWARE-VERIFIED native/Unity compilation | NOT-RUN !123/ABC, Next/Done and automatic session flow on final APK |
| Quest continuous publishing | QuestStreamer.cs, backend/app.py /api/rtc, web/rtc.js | SOFTWARE-VERIFIED encoded RTP and browser playback; not camera capture | NOT-RUN genuine Quest publisher and reconnection |
| Trusted HTTPS | scripts/https_readiness.py, start_demo.py; 4 readiness tests | PASS real disposable auth/private reads/WSS via verified TLS | Start a fresh URL only after marker/auth checks |
| Cross-network / TURN | shared ICE contract and authenticated optional TURN configuration | SOFTWARE-VERIFIED TURN serialization/validation; no real relay | BLOCKED free authorized relay or proven direct route plus separate devices |
| Laptop hotspot / movement | check-demo-network.ps1, network_config.py, launcher | PASS read-only discovery, no hard-coded gateway; hotspot link-local | BLOCKED actual owner-enabled hotspot/network membership; no settings changes |
| Processing / useful selection | backend/vision.py, OCR/detection; independent media/analysis queues | PASS 60-frame synthetic 2-selected comparison, actual OCR/YOLO | Field thresholds/quality study NOT-RUN |
| EN/FR OCR / enhancement | Tesseract eng+fra, CLAHE; evaluate_ocr/lowlight | PASS 4 rendered cards; raw/enhanced 4/4 each | No universal enhancement or physical-sign accuracy claim |
| Privacy redaction | backend/privacy.py, persistence, image reads/export, Gemini/Live guards | PASS fail-closed tests and 6 public frontal variants | Profile/occlusion/field false-negative study NOT-RUN; no anonymity guarantee |
| Multimedia DB / Auth / RLS | SupabaseRepository, private Storage, SQL migrations | PASS real disposable two-user and semantic tests | Production changes not authorized; original records untouched |
| Sessions / time / last-seen | backend/answers.py and app.py; chronological before-object filter | PASS real disposable EN/FR time/session/sign/backpack/before-chair/delete scenarios | Selected observations are not a full recording or physical location trace |
| Retention / deletion | backend/cleanup.py, owner queue, bounded claims and retry | PASS scoped real disposable row+Storage purge after grace | Production cleanup deployment APPROVAL-PENDING; globally disabled |
| Gemini regular / Live | backend/live.py, QuestConversation/Live; mock protocol tests | SOFTWARE-VERIFIED; real provider BLOCKED free-account verification | Legitimate no-billing access, minimal separate model tests |
| Local speech | Vosk/Piper EN/FR, browser local-speech.js | PASS actual generated-speech round trips; provider visible | NOT-RUN real headset/phone microphone and audible output |
| Mobile dashboard | six React pages, touch controls, auth/memory/assistant/settings, optional PWA | PASS Chrome Android emulation, 5 widths, EN/FR and axe checks | NOT-RUN physical browser capture/mic/PWA and mobile interruption |
| Worker production | deploy/cloudflare-worker.mjs + account-api.mjs | PASS public HTTPS/config/root; processing unavailable as advertised | No deployment needed/performed; real processing needs FastAPI |
| Research evidence | evidence/comparisons, experiments, logs, TEST_MATRIX.csv, PROFESSOR_DEFENSE | PASS reproducible software measures; provisional tiny detector annotations | Human feedback, physical accuracy and alternatives field study NOT-RUN |
| Academic mobile acceptance | responsive phone browser publishing preserves original phone path | APPROVAL-PENDING professor written confirmation | Ready-to-send PROFESSOR_APPROVAL_REQUEST.md; not sent |
| Release / backup | unique APK tool, credential scan, encrypted backup, verified Git bundle | PASS software checks; APK details in release-quest-apk.json | APPROVAL-PENDING install/review/merge; no main release |
