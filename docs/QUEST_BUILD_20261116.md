# Quest build and stock-device report ? 2026-11-16

## Verified desktop result

Unity 6000.3.0f1 (d1870ce95baf) compiled the application and created an actual
Android ARM64 IL2CPP development APK. Unity's build process exited 0. The original
CameraViewer and MultiObjectDetection scenes imported with no missing scripts;
this is not a physical camera/detection test. WorldOutLoud.unity was generated and
saved with the native components and model references.

APK: `quest/WorldOutLoud/Builds/WorldOutLoud.apk` ? 74,331,624 bytes.
SHA-256: `c751f26dedbda5fb3416e56b2884541956a74b8e99cc0e453c237fde0dd9cc68`.
Package: **org.worldoutloud.quest**, version0.1/code1.
Activity: **com.unity3d.player.UnityPlayerGameActivity**.
Minimum API32; compile/target API35; only arm64-v8a; libil2cpp.so present.
Android apksigner verifies APK Signature Scheme v2 with one signer. No shared
system UID is declared. This is a normal development APK, not a system package.

The Editor's licensing log reports Unity Personal, Assigned, Unlimited and
successfully resolved entitlements. No paid license, service or cloud build was
activated. This verifies the reported active product, not personal financial
eligibility. Installed Android tools: OpenJDK17.0.9, NDKr27c/27.2.12479018,
Build Tools36.0.0, platforms34/35/36, Gradle8.13 and Android plugin8.10.0.

## Actual failures and fixes

1. Meta's registry tarball aborted in UPM/npm and a direct transfer ended early.
   Its SHA-512 mismatch prevented import. The shared Python downloader now rejects
   a short Content-Length response before publishing it; its regression test passes.
2. The same Core85.0.0 release is published by Meta through Unity's official
   registry. Narrowing the Meta scope to MRUK lets Core resolve through Unity.
   Its separately packaged 151,930,622-byte archive supports range requests.
   Bounded verified ranges recovered the whole file; Unity's published SHA-1 was
   checked, then SHA-256 was pinned. Only the verified tarball was preloaded into
   Unity's normal cache; no SDK code or validation was patched.
   Reproduce an interrupted download with `python -m scripts.recover_quest_sdk`
   after the project has initialized the pinned Unity cache. Preserve your work
   and close a stalled Editor before retrying the normal build. The helper uses
   existing Node/npm and the existing ranged downloader; no new dependency.
3. Real compiler errors: WebRTC3.0 exposes GatheringState, not IceGatheringState;
   Unity's WaitForSecondsRealtime requires float. Both were corrected in the
   shared streamer using the pinned API and Mathf.
4. OpenXR rejected the template's optional Vulkan-only subsampled layout under
   GLES3. The app generator disables that unused optimization. It also selects
   GameActivity and its official theme/native-library metadata, declares required
   passthrough/scene support and system keyboard, and removes unused hand blocks.
   These are application/project settings, never headset OS changes.
5. Gradle attempted the template's uninstalled target SDK32. The app now targets
   installed SDK35 while retaining minimum32. No missing license was forged.
6. The signature tool initially inherited a stale system JAVA_HOME. Setting only
   that verification process to Unity's bundled JDK fixed it; global settings
   were not edited.

Core distribution: https://packages.unity.com/com.meta.xr.sdk.core
Published archive SHA-1: f8b4cfb2789f06cb55ea30b9a379bf52c98d1af3.
Verified archive SHA-256: 13858b25908ef81c983dd09baefd9f68e9425919f5ce6b6539a68b2cee3f5835.
The Meta and Unity tarballs are different distributions; their hashes are not
interchangeable. The official sample stays pinned at
3baac1a1a53aa00af3f639425914f14238a97f84, with both model hashes verified.

## Model and regression evidence

A genuine Unity Inference Engine2.2.1 CPU run of the official converted model on a
synthetic zero tensor passed: Nx4 float boxes, N integer classes and N finite
confidence values in [0,1]. There were 8,400 raw candidate rows, not 8,400 accepted
objects. The first cold validation took3663.25ms including load/inference/readback.
A subsequent cached validation took169.77ms. These are individual desktop runs,
not accuracy or Quest GPU/FPS evidence. Raw logs remain ignored;
sanitized excerpts and machine-readable APK results live under root evidence/.

Final local collector:64 Python passed,3 opt-in cloud skipped,11 JavaScript passed,
11 compiled native core checks passed, eight C# files syntax-checked, frontend
production build, model inspection, SQL grammar, secret scan and Python compile
passed. Real disposable cloud tests from the earlier delivery remain separate;
no production Supabase changes or new destructive cloud tests occurred here.

## Permissions inspected in the actual APK

- INTERNET/ACCESS_NETWORK_STATE: authenticated backend/WebRTC networking.
- RECORD_AUDIO: optional, consented voice input through the normal permission dialog.
- HEADSET_CAMERA and USE_SCENE: official Meta camera/spatial data; normal app consent.
- MODIFY_AUDIO_SETTINGS and legacy BLUETOOTH: Unity audio library declarations.
  WorldOutLoud code does not pair devices or configure Bluetooth/headset settings.
- USE_ANCHOR_API: inherited Meta spatial/scene integration, not shared-anchor or
  identity functionality. The project disables body, face, eye and shared-anchor
  support; it does not implement face recognition.
- org.worldoutloud.quest.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION: AndroidX's
  signature-protected receiver permission, scoped to this application.

No privileged ADB grant or hidden system permission is used. Declared permissions
do not establish runtime success; camera/microphone/scene consent still needs a
real device. See evidence/test-results/quest-apk-20261116.json for the full list.

## Stock-safe device installation and remaining gates

No Quest was detected. The user-provided wireless endpoint refused the standard
ADB connection. No other ports were scanned or enabled. Explicit commands were
adb connect to that endpoint and adb devices -l; Unity also starts/stops its
host-side ADB server as normal Android tooling housekeeping. No on-device shell,
install or launch command was executed. No firmware, bootloader, recovery,
partition, Meta app, privileged state or headset OS setting was modified by this
work. This is an audit of our actions, not a forensic assertion about prior history.

Use an already-authorized USB connection only. Do not change developer, security,
networking, boundary or accessibility settings. If ADB is unavailable/unauthorized,
leave installation blocked. Follow quest/STOCK_DEVICE_POLICY.md.

Before installation, repeat aapt2 badging/permission inspection and confirm the
exact package ID. Use read-only device model/manufacturer checks and explicitly
select the intended Quest serial. If an existing package is present, its pm path
must be the normal /data/app environment; stop on any unexpected system path.

```powershell
tools/android/platform-tools/adb.exe devices -l
# Replace SERIAL with the already-authorized Quest's actual serial:
tools/android/platform-tools/adb.exe -s SERIAL shell getprop ro.product.model
tools/android/platform-tools/adb.exe -s SERIAL shell getprop ro.product.manufacturer
tools/android/platform-tools/adb.exe -s SERIAL shell pm path org.worldoutloud.quest
tools/android/platform-tools/adb.exe -s SERIAL install -r quest/WorldOutLoud/Builds/WorldOutLoud.apk
tools/android/platform-tools/adb.exe -s SERIAL shell am start -n org.worldoutloud.quest/com.unity3d.player.UnityPlayerGameActivity
```

Do not add -g/-d, uninstall or clear data. Stop on signature/version conflicts.
After installation use read-only pm path to verify /data/app placement and logcat
limited to the WorldOutLoud PID. Grant requested app permissions through normal
system dialogs. Runtime also needs the existing private app configuration and an
HTTPS backend already trusted by stock Android; do not install CAs or bypass TLS.

Physical camera, YOLO/GPU, approximate distance calibration, video encoder/WebRTC,
mic/speaker/echo/recovery and EN/FR interaction tests remain NOT-RUN. Gemini Live
real-model access and conversation remain unverified. No software-only test is
presented as physical headset execution.
