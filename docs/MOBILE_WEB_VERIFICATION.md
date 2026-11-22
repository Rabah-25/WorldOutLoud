> Current final verification (21 November 2026): [release report](FINAL_RELEASE_REPORT.md) and [complete requirements matrix](FINAL_REQUIREMENTS_MATRIX.md) supersede earlier snapshots below. Final hardware acceptance is pending; historical success does not verify the new APK.

Latest actual Android Chrome emulation passed touch navigation, authenticated640x360 changing video, search, provider visibility, history/settings/EN-FR and logout. Six-view five-width accessibility QA also passed. Physical phone camera/mic/PWA/OS suspension tests remain NOT-RUN. No readable standalone phone APK exists; all7 readable APKs in the permanent tree identify as Quest. Ten ignored test directories remain unreadable without ACL changes.

# Phone browser verification

The sole native target is Quest3S. The existing React dashboard is the Android phone application experience, accessed directly through the browser; PWA installation is optional. No source APK, native phone dependencies or phone build task remains in the active project. Existing Git history preserves withdrawn work without a new backup.

| Capability | Verification and boundary |
|---|---|
| Responsive six views, EN/FR | PASS local Chromium five widths, authored signed-out/account fixtures, axe and focus; no physical phone claim |
| Authentication/private API | PASS actual disposable Supabase login and owner RLS/software tests; production environment unchanged |
| Quest live viewer | SOFTWARE-VERIFIED actual encoded generated video through FastAPI into browser; genuine Quest RTP/hotspot NOT-RUN |
| Visual memory, session recall, AI, history, settings | Existing shared React/Supabase functionality; mobile-emulation real-path result in `evidence/archive/unagreed-local-provider/test-results/offline-browser.json`; typed answers use real saved evidence |
| Browser camera publishing | Preserved getUserMedia + authenticated WebRTC, existing backend protocol; physical phone permissions/orientation/background behavior NOT-RUN |
| Local speech | Actual EN/FR Vosk/Piper synthesized roundtrips PASS; physical browser microphone/speaker NOT-RUN |
| Optional PWA | Existing manifest/icons verified; no offline private cache/service worker; installation unnecessary and physical install NOT-RUN |
| Secure laptop connection | Standard trusted HTTPS and same owner account required; public tunnel DNS and cross-network media remain separate blockers |

The original assignment's phone/mobile requirement still needs professor acceptance of browser-based phone functionality. This is an academic approval gate, not a requirement to implement another native application. See MOBILE.md for browser-only instructions and REMAINING_HARDWARE_ACCEPTANCE.md for later physical tests. Quest project/toolchain/APKs are protected and verified separately.

Latest real mobile-emulation result: PASS,640x360 changing decoded video, real disposable login, session search/evidence answer, persisted history and French settings. The first extended browser check matched hidden text on the previous page; scoping to visible role=heading corrected the test selector, with no frontend workaround. Scope/removal/Quest preservation evidence: `evidence/test-results/browser-only-scope.json`.
