# Android phone verification - 21 November 2026

The previous hybrid `org.worldoutloud.phone` is preserved and its signed build passed again. It remains a browser/dashboard option. A separate native CameraX publisher now exists at `android/native`, package `org.worldoutloud.phone.nativeapp`; [build and use](../android/native/README.md). Do not assume the hybrid alone satisfies the professor's independent phone requirement. Quest substitution is still unapproved.

| Path | Implementation and verification | Remaining gate |
|---|---|---|
| CameraX preview/analysis | SOFTWARE-VERIFIED: Java compiles against CameraX 1.4.2; bounded rear-camera lifecycle; seven JVM checks include plane copy/stride, truncated buffers, rotations, HTTPS origins, safe errors and bounded retry | NOT-RUN physical phone or emulator; no installed emulator system image |
| Authentication and configuration | SOFTWARE-VERIFIED: normal native fields; RAM tokens, refresh, origin binding, standard HTTPS, redirects disabled, private configuration not embedded | Same disposable user/device login acceptance |
| WebRTC publisher | SOFTWARE-VERIFIED: native org.webrtc factory/ICE/offer/answer and real existing API; canonical I420 rotations, session ID, owner peer shutdown, freshness check, bounded recovery | Actual CameraX -> RTP -> laptop -> viewer NOT-RUN; software backend RTP tested separately |
| Memory and speech | SOFTWARE-VERIFIED source/API compilation; owner session in typed and six-second mic requests; local EN/FR backend speech tested using synthesized inputs | Physical microphone/playback and permission denial NOT-RUN |
| EN/FR and stop | SOFTWARE-VERIFIED compiled native strings; language switch/background stop camera, source, peer, HTTP and audio work | UI touch, orientation change, background/resume and thermal trials NOT-RUN |
| Development APK | PASS real Gradle assemble + seven tests + apksigner; metadata/hashes in `evidence/test-results/offline-build-artifacts.json` | No application installed or updated |

Build errors encountered and repaired: UTF-8 BOM in Gradle files/properties; absent default build-tools35 resolved by explicitly using installed36; ambiguous AudioTrack import; a diagnostic callback's wrong variable. Network-restricted Gradle plugin lookup failed in the sandbox; the normal authorized cache/network build passed. No TLS bypass, license bypass, paid tool or device change. Java compiler still reports deprecated platform calls (AudioRecord/AudioTrack legacy constructors); compatible SDK35 compile is not a guarantee for every phone. Dependency warnings/notes remain in sanitized build evidence.
