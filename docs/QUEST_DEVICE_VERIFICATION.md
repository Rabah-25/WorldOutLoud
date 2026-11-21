> Current final verification (21 November 2026): [release report](FINAL_RELEASE_REPORT.md) and [complete requirements matrix](FINAL_REQUIREMENTS_MATRIX.md) supersede earlier snapshots below. Final hardware acceptance is pending; historical success does not verify the new APK.

Final run: targeted read-only USB diagnostics and installed WorldOutLoud APK pull verified original package/signature. The app diagnostic file was Nov18 and stale; no final camera/GPU/depth/audio result was inferred. No launch, installation, permission grant, settings or firmware change performed. See evidence/hardware/release-quest-readonly.json and release-installed-package.json.

# Latest offline build boundary - 21 November 2026

No headset commands, launch, update, permission grants or settings changes were performed in the autonomous completion task. The existing installed app and original APK are preserved. New actual signed Quest build PASS: `Builds/Recovery/WorldOutLoud-offline-20261121-173023.apk`,org.worldoutloud.quest,ARM64 IL2CPP. [Identity/hash/manifest](../evidence/test-results/offline-build-artifacts.json). **The new APK was not installed.** Physical capture/GPU labels/depth/audio/login/Quest RTP are NOT-RUN for this build. Historical observations below do not verify the new source.

[Required later hardware acceptance](REMAINING_HARDWARE_ACCEPTANCE.md) is explicit and requires no interaction now. No firmware, bootloader, system partition, Meta app, security or deliberate settings modification was performed. Preserved original APK SHA256: `34e6d234e33095b5a2c053289ddc5ccc5e54be45524de466dd5537bf6e7d13b6`.

---

# Physical Quest verification — 21 November 2026

Authorized USB discovery: PASS, Quest 3S, Android 14, incremental build 4183210015200610. Existing app `org.worldoutloud.quest` code 1/version 0.1, minSdk32/target35. Camera/scene/microphone permissions were already granted; no ADB grants. App was initially not running, then normal `am start -n org.worldoutloud.quest/com.unity3d.player.UnityPlayerGameActivity` succeeded and app process/diagnostics were present.

Allowed operations actually executed (all device commands explicitly targeted the authorized serial): `getprop` for model/release/build, `pm path`, `dumpsys package org.worldoutloud.quest`, `pidof org.worldoutloud.quest`, `ip -o -4 addr show wlan0`, app-private diagnostic filename discovery, `logcat --pid=APP_PID`, read of app external-files `diagnostics.json`, pull of the installed base APK, and the above normal app launch. No installed application was replaced. Installed base SHA matches preserved laptop APK. No uninstall, clear data, force permissions, privileged command, firmware, partition, Meta app or system-setting modifications occurred in this session.

Snapshot after launch: local mode, camera Stopped/FPS0, GPUCompute ready, no last application error. This verifies startup and inference-worker initialization, **not** real inference or camera capture. Asked the user to press A in local mode and report FPS/labels after 15 seconds. Until that interaction and fresh diagnostics arrive: capture, real labels, depth, microphone playback, thermal/performance and stop/restart remain NOT-RUN. No device footage or credential screenshots collected.

`powershell -NoProfile -ExecutionPolicy RemoteSigned -File scripts/check-quest-connection.ps1` provides read-only diagnostics. Optional `-Backend https://CURRENT-TRUSTED-ORIGIN` checks config/TLS. Optional process-only `WOL_DIAGNOSTIC_TOKEN` enables private stream-status reads; never store it in a script or commit. A failed connection is not classified as ICE without evidence; DNS/TLS/HTTP exception category is reported for local investigation. Counters alone cannot establish fresh changing viewer video.
