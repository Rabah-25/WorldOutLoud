# Native phone publisher

This is an independently installed CameraX + native WebRTC phone application, separate from the preserved hybrid viewer in `android/`. Package: `org.worldoutloud.phone.nativeapp`. It is not a Quest application and must never be installed on the Quest as a sample. Java reuses this repository's Android language and installed JDK; CameraX is the official Jetpack capture/lifecycle implementation. This is an engineering choice, not a claim of professor approval.

From the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File android/native/build.ps1
```

The process-scoped execution policy only runs this local host script. It does not change Windows or headset settings. Free installed tools: Unity 6000.3.0f1 Android tools (or supply `-AndroidTools`), OpenJDK 17, Gradle 8.13 launcher, SDK platform 35/build-tools 36.0.0. Android Gradle Plugin 8.10.0, CameraX 1.4.2, Activity 1.10.1, webrtc-sdk Android 144.7559.15 and JUnit 4.13.2 are pinned. Initial build requires Google Maven/Maven Central access. No paid build service. The script assembles, runs seven JVM tests, verifies the development signature and copies into a new timestamped `build-artifacts/` directory. Keep the debug keystore private; do not replace the Quest signing key. These are development APKs, not Play releases.

On a consenting phone (NOT-RUN in this task): enter the verified FastAPI HTTPS **origin**, email/password for the same disposable user as the dashboard, connect, consent and Start rear camera. Accept ordinary camera permission. The native preview and bounded CameraX analysis feed canonical upright I420 pixels directly to libwebrtc, not JPEG uploads or a WebView. Backend received-frame counters must advance before calling it live. Portrait/landscape plane transforms are JVM-tested; sensor/device interoperability still needs acceptance. CameraX KEEP_ONLY_LATEST, 15 FPS input throttling and one analyzer worker bound frame work.

Stop/background closes capture/peer/audio, invalidates pending results and requests authenticated peer deletion. Foreground retries wait 2/4/8/16 seconds then require Start; changing language stops capture and reloads EN/FR labels. Tokens and passwords remain RAM-only; field state saving/Android backup are disabled. Native TLS validation and redirect refusal apply to all private requests. Errors display a category or HTTP status, never server messages containing credentials. The memory button uses this session; six-second speech uses the backend's local EN/FR Vosk/Piper fallback and 24 kHz playback. No claim of physical microphone or speaker testing.

Network prerequisites and limits: [hotspot guide](../../docs/LAPTOP_HOTSPOT_DEMO.md). Public HTTPS signaling does not relay media. The permanent read-only Worker cannot process CameraX video. No phone/emulator was available; see [verification](../../docs/ANDROID_PHONE_VERIFICATION.md). Third-party terms: [notices](THIRD_PARTY_NOTICES.md).
