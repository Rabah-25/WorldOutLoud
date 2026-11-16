# Desktop build PASS; device tests NOT-RUN

Unity6000.3.0f1 and Android modules are installed. An actual ARM64 IL2CPP APK
was created and inspected on 2026-11-16. No accessible Quest, headset screenshot,
physical distance score or device performance trace exists. See docs/QUEST_BUILD_20261116.md.

1. Record device model, Horizon OS, Unity editor, SDK versions, upstream/model hashes.
2. Import/compile official CameraViewer and MultiObjectDetection on the computer.
   Do not install separate sample APKs; device installation is restricted to the
   verified org.worldoutloud.quest package. Follow quest/STOCK_DEVICE_POLICY.md.
3. Confirm raw left-camera texture using a moving printed clock/checkerboard. Check
   image rotation, mirror and aspect ratio; compare all four box corners against the
   real scene before accepting depth alignment.
4. Run WorldOutLoud and show a second authorized browser viewer's moving video. Disconnect
   the server and camera permission to verify failure is visible. Save receiver RTP
   stats and a consent-safe screen recording; a still frame is insufficient evidence.
5. Tape-measure objects at .5, 1, 2 and 3m with matte/glass/dark/moving surfaces. Record
   predicted range/null, confidence, capture timestamp, inference age and absolute error.
   Test fast head motion, tracking loss, depth unavailability and box edges. Null is
   an unavailable measurement, not zero error. Current depth is not historical depth.
6. Compare stream-only, inference-only and combined operation for at least ten minutes.
   Record actual video FPS, detection FPS, dropped/expired results, p50/p95 latency,
   CPU/GPU/temperature, RAM and battery change. Do not infer these from coroutine design.
7. EN/FR speech: real model handshake, spoken questions/answers, memory tool, unseen
   evidence, speaker echo, interruption, network loss, session resumption and exhausted
   quota. Repeat with local fallback; record model IDs and local voice/model licenses.
8. Test denied permissions, B stop, background/pause, A reconsent, expired token and
   unauthorized viewer. Verify camera/microphone stop and no cloud data when disabled.

Use only existing authorized ADB connectivity and standard app-only operations;
never change headset OS, firmware, developer/network/security settings or Meta apps.
Keep raw captures private until sanitized
and consent reviewed. Populate TEST_MATRIX.csv with actual logs/measurements only.
