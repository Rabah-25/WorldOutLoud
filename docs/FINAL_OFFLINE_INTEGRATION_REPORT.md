> Current final verification (21 November 2026): [release report](FINAL_RELEASE_REPORT.md) and [complete requirements matrix](FINAL_REQUIREMENTS_MATRIX.md) supersede earlier snapshots below. Final hardware acceptance is pending; historical success does not verify the new APK.

# Final software integration and browser-only mobile scope

The permanent project is `C:\Users\Lenovo\Documents\VrProject\WorldOutLoud`, branch `feature/final-offline-completion`, based on PR3 commit `11626c6`. Quest3S Unity is the only native application. Android phones use the same responsive React dashboard directly in Chrome or another supported browser; optional PWA only. The withdrawn standalone phone source remains in existing Git history. Its active directories, generated APKs, project caches, exclusive dependencies/tests/build scripts and install instructions were removed; no extra backup was created.

## Preserved implementation

Quest passthrough capture/YOLOv9t/depth, native login, consent and WebRTC source remain unchanged by the scope correction. The existing successful Unity6000.3.0f1 ARM64 IL2CPP build is preserved. Original `quest/WorldOutLoud/Builds/WorldOutLoud.apk` SHA256 `34e6d234e33095b5a2c053289ddc5ccc5e54be45524de466dd5537bf6e7d13b6`; offline build `Builds/Recovery/WorldOutLoud-offline-20261121-173023.apk` SHA256 `0f0d94d6c053637a9827395b942a6c901c003ac38b58b41be287dfecdf1a613e`,99,107,616 bytes. Shared Android SDK/NDK/JDK/ADB, signing configuration, Meta packages, manifests and Quest Java plugins are protected. Artifact metadata: `evidence/test-results/offline-build-artifacts.json`.

Previous software improvements remain: owned authenticated WebRTC peer shutdown, bounded auth/ICE/tasks/buffers, cancelled negotiations, fresh frame age, Quest capture generations/stale inference rejection, profile/mirrored face masks and fail-closed storage/provider/image routes, two-thread OpenCV cap, shared DNN locking, per-session image deduplication, EN/FR session follow-up/time/semantic retrieval, local Vosk/Piper fallback and private Supabase storage. No local persistent memory fallback or production schema/data mutation.

## Verification

Current scope regression:86 Python passed/3 opt-in skipped;25 JavaScript passed (includes sole-native-target guard);25 Quest core checks,11 C# source files with zero syntax errors; Vite production build PASS. Real disposable cloud checks previously passed2 tests/1 administrative cleanup skip. Browser six-view EN/FR layouts at five sizes, axe/focus/auth/memory/answer/logout checks passed again. [Mobile verification](MOBILE_WEB_VERIFICATION.md) records actual browser/emulation tests separately from physical Android acceptance.

The real software demo uses generated encoded video, actual HTTP/aiortc, real OpenCV/ONNX/Tesseract, private disposable Supabase/vector memory, actual local Vosk/Piper and a Chrome viewer. `evidence/test-results/offline-software-demo.json` is the latest measured result, including source type, FPS, matched media-PTS latency, CPU/RAM, local speech timing, viewer dimensions and cleanup. It is not Quest capture or microphone evidence. The Android Chrome emulation exercises actual sign-in, changing video, session search, AI answer, history and French settings without installing an application. Fixture-only browser results are labeled separately.

Six decoded JPEG variants passed annotated face-centre checks; profile/mirror box transforms also have an injected-box contract test. Haar detectors can miss occluded/tiny/profile faces; no perfect anonymity or field accuracy is claimed. Redaction failures block persistence/provider images; raw consented live input to the trusted laptop remains a distinct boundary. Source impairment tests simulate frame omission/delay, not Internet packet-loss statistics.

A previous temporary trusted-HTTPS experiment failed normal DNS before auth/ICE/media. No TLS bypass/certificate installation or persistent tunnel was used. Cross-network media still requires reachable UDP or a verified authorized free authenticated relay; no paid/public anonymous TURN provisioned. The permanent Worker is unchanged and does not run FastAPI/vision/aiortc/speech. Gemini real generation/free account entitlement remains BLOCKED, with protocol mocks and local fallback clearly distinguished.

## Reproduction and remaining gates

```powershell
cd C:\Users\Lenovo\Documents\VrProject\WorldOutLoud
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify-project.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run-end-to-end-demo.ps1
```

The verifier uses no phone build target. Optional `-Unity` verifies/builds only the Quest; `-Demo` explicitly runs disposable software integration. The demo requires local model/speech assets, distinct authorized `.env.disposable`, two test accounts, ignored Playwright tooling and Chrome/Edge. If those are unavailable, run the contract verifier and label cloud/demo NOT-RUN; never silently substitute production. The name-only first-run checker exposes no values.

The demo stops publisher/viewer, queues deletion only of its own session observations, logs out and shuts down its browser/server. Queue deletion hides rows immediately; actual Storage purge is deferred to the existing cleanup worker, which remains disabled during diagnostics. Q&A retains its existing24-hour retention. No administrative project-wide sweep, production access/write, new migration, billing activation or paid infrastructure.

[Hardware gates](REMAINING_HARDWARE_ACCEPTANCE.md): actual Quest capture/recognition/depth/native keyboard/audio/media, physical phone browser camera/audio, genuine hotspot and different-network streaming, provider access and human accuracy/feedback. Professor acceptance of browser-based phone capture remains outstanding without reintroducing a native app. No APK was installed, no headset settings/system/firmware changed, and no physical interaction was requested. Legacy three-record local recovery data and private configuration remain untouched.

Draft review is stacked onto `fix/quest-build-verification`; existing PRs1/2/3, main and dev are not rewritten or merged. Source fixes and documentation are AI-assisted and require student review. [Current matrix](PROJECT_COMPLETION_STATUS.md) and [presentation](FINAL_PRESENTATION_DEMO.md) distinguish source, compiled, software, cloud and hardware evidence.

Scope correction verification: fresh Unity script compilation/import exit0 with unchanged tracked Quest hashes; all3 protected APK hashes preserved. No readable phone APK remains;5 readable APKs were identified as org.worldoutloud.quest (including existing cache/original copies). Some ignored pytest temporary directories are unreadable; that scan limit is recorded explicitly. Current source/build roots contain no phone application, and all known phone artifacts under the removed root are deleted. See `evidence/test-results/browser-only-scope.json`.
