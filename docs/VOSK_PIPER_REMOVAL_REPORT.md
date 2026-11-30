# Vosk and Piper removal report - 22 November 2026

## Result

**Complete active-engine removal.** Gemini Live (`gemini-3.8-live`) is the only speech recognition and speech generation system. Gemini3.5Flash-Lite visual intelligence is preserved. No replacement speech model or browser speech-recognition/synthesis provider is present. The microphone, shared PCM framing/worklet, authenticated Live socket, speaker playback, interruption, memory tools, privacy, camera/YOLO/depth and WebRTC remain.

Work: `feature/final-ai-network-integration`, [draft PR5](https://github.com/Rabah-25/WorldOutLoud/pull/5). Implementation commits3b547b0 andce3b83f; the final evidence commit follows them. No merge, force-push, production deployment/data operation or headset installation.

## Physical assets and dependencies

Deleted **161 exact project-owned model/voice/download files,565532352bytes** from `models/speech`, then removed only empty directories. This includes both EN/FR recognition models, both EN/FR voice ONNX/config/model cards, downloaded archives and partial chunks. Every path, size and deletion result is listed in [speech-removed-assets.json](../evidence/test-results/speech-removed-assets.json). No global model cache or unrelated model/tool was deleted.

Uninstalled from this project's `.venv` only:

| Package | Version | Ownership |
|---|---|---|
| vosk |0.3.45| Retired recognizer |
| piper-tts |1.8.0| Retired voice generator and owned executable/data |
| srt |3.5.3| Used only by the recognizer |
| pathvalidate |3.3.1| Used only by the voice generator |
| requests |2.34.2| Installed reverse dependency only from the recognizer |
| charset-normalizer |3.5.2| Used only by requests in this environment |
| urllib3 |2.8.0| Used only by requests in this environment |

The dependency graph was inspected before removal. Shared onnxruntime, cffi, tqdm, websockets, httpx, certifi and idna remain for embeddings, media, downloads and authentication. `pip check`: **No broken requirements found**. No global Python environment was changed. Engine executable/package paths, including `piper.exe` and recognition/phoneme binaries recorded by their package distributions, are removed. Exact engine package RECORD paths and absence checks: [speech-package-removal.json](../evidence/test-results/speech-package-removal.json); uninstall/version receipt: [package log](../evidence/logs/speech-package-uninstall.txt).

Also deleted36 obsolete compiled/dummy test-fixture files and25 obsolete temporary source/log/config-report files by exact file path. Lists: [cache files](../evidence/test-results/speech-removed-cache-files.json), [temporary files](../evidence/test-results/speech-removed-temporary-files.json). There was no `git clean`, recursive blanket deletion, directory symlink traversal, global cache purge or backup deletion. Existing Git history/backups retain their historical snapshots by design.

## Deleted and replaced source

- `backend/speech.py`
- `scripts/evaluate_speech.py`
- `scripts/fetch_speech_assets.py`
- `requirements-speech.txt`
- `tests/test_speech_memory.py`
- `web/local-speech.js`
- `tests/local-speech.test.js`

The generic range downloader previously housed in the removed setup script is still required by Quest SDK recovery. It was extracted unchanged to `scripts/range_download.py`; `recover_quest_sdk.py` and all three download-security tests now use the neutral module. No engine model URLs or voice configuration remain there.

Shared PCM encode/playback helpers moved to `web/audio.js`; their tests moved to `tests/audio.test.js`. Removed engine-specific tests; retained generic audio, cancellation and SDK tests. `/api/speech`, its request schema, processing functions and local speech-lock/configuration field are removed. Typed `/api/ask` still works and its real TCP-abort cancellation regression remains.

QuestConversation no longer has fallback state, utterance accumulation, fallback HTTP requests or fallback retry transitions. Its microphone capture, Live socket, telemetry, playback queue and interrupt/Stop handling remain. QuestSession no longer accepts or enables a fallback voice setting; the trusted-backend setup enables Live. The Editor build self-check now verifies actual Live cancellation and playback/notification clearing instead of reflecting a deleted fallback-only field.

The React UI exposes Gemini Live only; it no longer offers browser recognition, browser synthesis or local speech selection. Typed responses stay text. Proactive alerts keep private text output; spoken announcements are queued to an already active, owner-authenticated Gemini Live session. They wait for idle conversation, expire after8seconds and recheck fresh RTP/native detections. No verified Live session means `GEMINI_LIVE_UNAVAILABLE`, not a substitute synthesizer. No microphone starts without normal consent.

## Configuration, startup and documentation

Removed engine keys from `.env.example` and the local private `.env`, preserving every other line/value, including Supabase/Gemini credentials. No production data or schema was accessed/modified. Removed `ALLOW_LOCAL_SPEECH`, recognition-model paths and voice-model/executable paths; exact key names without values are recorded in [source/configuration removal](../evidence/test-results/speech-source-removal.json). Startup and disposable integration scripts no longer configure or invoke them. Updated configuration/callers include `quest/session.example.json`, `QuestSession.cs`, `scripts/start_demo.py`, `scripts/run_disposable_checks.py`, `scripts/preflight.py` and the browser fixture validator. The obsolete dedicated dependency manifest is deleted; root Python/npm manifests/lockfiles have no retired engine dependency. Docker and CI were checked; no engine-specific requirement remains.

Updated architecture, README/Quest README, startup/evaluation guides, privacy, comparisons, mobile documentation, requirements matrix, defense guide and speech documentation. Current voice documentation is [GEMINI_LIVE.md](GEMINI_LIVE.md). The obsolete fallback guide is deleted. Engine-specific setup/results were removed from active documentation/evidence; original historical records remain in Git and preserved external backups. Deletion-audit manifests and this report intentionally retain retired names to document what was removed; they are not implementations or setup instructions.

## Verification

- Full Python suite: **143 passed,5 opt-in integration tests skipped**. Two engine-only tests were removed; generic shared-download tests were preserved. Added4 Live-only route/EN/FR repeated-turn/announcement contracts. These mocks do not establish real provider speech quality.
- JavaScript suite: **26 passed**. Removed3 retired bounded-capture-path tests; retained PCM encoding, fractional-rate worklet and playback cancellation checks, plus existing Live interruption/late-audio/resource cleanup tests.
- React production build,25 Quest core checks,11 C# syntax files and credential scan: PASS.
- Actual isolated Chrome EN/FR AI-view rendering at390/768/1280px: PASS with authored blocked-provider configuration, Gemini-only voice and no overflow. No real browser microphone/provider claim.
- Actual encoded same-host RTP across separate processes: PASS pause/resume, republishing, owner denial and cleanup in6.97seconds. Synthetic pixels and Auth/Storage contract fixtures; no physical Quest or real database mutation.
- Preflight actually loaded OCR/YOLO/embedding engines after package/model removal: PASS. It correctly reports blocked provider eligibility and native APK/source mismatch rather than readiness.
- `pip check`: PASS. Imports for both removed engines are absent; no owned engine model/package/executable path remains under models/tools/.venv. Searches for the requested engine names and obsolete speech aliases have no active-code/configuration hit. Remaining intentional matches are this report and its links, exact removal manifests/package logs and protected historical Git/backup records. Generic speech/audio terms are Gemini infrastructure and are retained.

## Unity and protected APKs

All **six pre-existing APKs** were hashed again against the preserved inventory; every hash matches. Their APK entries have no bundled retired engine package/model path. They remain historical binaries, not evidence that the new native cleanup was installed. All backups remain untouched. See [preserved APK receipt](../evidence/test-results/live-only-preserved-apks.json).

A separate new APK build was attempted without overwriting any old APK. The first attempt found a stale Editor reflection test for the deleted fallback field; that test was corrected. The next Editor run **compiled C# and executed CPU model, PCM decode/bounds/drain/Live-cancellation, ICE and consent checks successfully**, then the player build failed with `com.unity.editor.headless` entitlement404 and **Error building player because build target was unsupported**. No new APK was created. This is an observed player entitlement/build-target blocker, not evidence that the user's visible Unity Personal license is missing. No license files, account credentials, SDK installation or entitlement state were reset. [Build receipt](../evidence/test-results/live-only-unity-build.json).

## Real Gemini Live and hardware status

Actual Gemini vision/Live calls: **0**. Project-specific Free tier, no-billing status and model quotas remain unverified; existing fail-closed gates prevent requests. EN/FR microphone-to-provider, natural follow-ups, real generated audio, interruptions and device speaker audibility are therefore BLOCKED/NOT TESTED. Protocol/audio/repeated-turn/announcement/429 tests are contract tests only. Camera, typed evidence and diagnostic backend functionality remain independent of those provider gates.

No Quest installation, ADB command, firmware/system/security change, certificate installation or unrelated application change was performed. The headset was not used. The remaining external blockers are legitimate Gemini account eligibility and Unity player entitlement/Android-target availability for a new native build. **The Vosk/Piper source, packages, executables and model cleanup itself is complete.**

The explicit-path repository-wide reference audit (including hidden configuration/workflows) is [live-only-reference-audit.json](../evidence/test-results/live-only-reference-audit.json). All literal hits are classified removal records/report links; there is no unclassified active implementation.

## Final private-environment and build audit, 22 November 2026

[Final Gemini-only APK status](archive/FINAL_GEMINI_ONLY_APK_STATUS.md) supersedes earlier counts/readiness above:146 Python passed,6 skipped;26 JavaScript;25 Quest core checks;11 syntax files; React build, credential scan and pip consistency PASS. The actual private environment was already free of retired keys; only the two explicit public Gemini model declarations needed correction after a verified encrypted backup outside Git. Unrelated credentials/values were preserved. New environment validators reject obsolete settings rather than silently ignoring them.

The additional inactive project-owned local-provider downloads were removed file by file:6,093 files /3,381,709,037 bytes; `models/vlm` and `tools/llama` are now absent. This resolves the earlier blocked directory-cleanup item without changing global/shared resources.

C# and Editor checks executed, but the exact final APK player build failed because Android is unavailable to BuildPipeline. Headless entitlement404 did not prevent the standalone diagnostic exiting0; the normal Editor separately stalls on UI entitlement404. No new APK exists. All six old APK hashes match. Real disposable read-only private-image/RLS/vector RPC tests passed; the original write-heavy semantic test hit the other account's existing quota and remains failed. Selected-account reserve is54/60 required. Gemini provider calls remain0 because Free eligibility is unverified. No headset or production operation was performed.

## Verified provider configuration, 24 November2026

Gemini Live3.8 is now selected and genuinely tested. [Current Free-tier/provider/APK evidence](GEMINI_FREE_TIER_VERIFICATION.md) supersedes the earlier eligibility/build blocker. No removed speech model was reintroduced; all PCM/microphone/playback infrastructure remains.
