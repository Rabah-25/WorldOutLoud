# Native Quest 3S application

Open **WorldOutLoud/** as a Unity project. It contains native camera, inference,
depth, continuous WebRTC, microphone/audio and conversation source and a scene/APK
generator. **Unity Android compilation and APK creation passed on 2026-11-16;
physical camera capture and GPU execution were verified on 2026-11-17. Automatic
production sign-in and actual Quest-to-permanent-dashboard video were verified on
2026-11-29.** Normal releases now use the owner's explicitly selected embedded
production account and stable endpoint discovery; no login/mode buttons are needed.
See [production startup and its security limitation](../docs/QUEST_PRODUCTION_AUTOSTART.md)
and [dated acceptance results](../docs/FINAL_PRODUCTION_ACCEPTANCE_REPORT.md). See
[the camera report](../docs/QUEST_CAMERA_REPAIR_20261117.md) and
[the sign-in history](../docs/QUEST_SIGNIN_20261118.md).
The legacy snapshot uploader has been removed; this app uses continuous WebRTC.

## Exact baseline

| Dependency | Pin |
|---|---|
| Unity + Android SDK/NDK/OpenJDK modules | 6000.3.0f1 |
| Official Meta sample | 3baac1a1a53aa00af3f639425914f14238a97f84 |
| MRUK / transitive Meta XR Core | 85.0.0 |
| Inference Engine | 2.2.1 |
| Unity WebRTC | 3.0.0 |
| OpenXR / XR Management | 1.15.1 / 4.5.4 |
| Newtonsoft JSON | 3.2.1 |
| Model | Official converted Uint8 YOLOv9t |
| Device target | Quest 3S, Horizon OS 85+ for this pinned camera path |

Meta's sample used editor 6000.0.66f2. WebRTC's current platform documentation lists
6000.3 and Android ARM64, and the pinned upgrade now compiles and builds on Windows. WebRTC
is upstream-deprecated; runtime compatibility still needs headset testing. The generated packages-lock.json
now pins the successfully resolved dependencies. Use an
eligible free Unity Personal license only; do not buy a license or cloud build.

## Build

1. Install the pinned editor and Android modules with Unity Hub.
2. From repository root: `powershell -ExecutionPolicy Bypass -File quest/bootstrap.ps1`.
   It fetches the exact official commit, checks model hashes, preserves licenses,
   and imports the original Assets and ProjectSettings. It refuses to overwrite an
   existing OfficialMeta directory. Third-party assets are ignored in Git and
   reproducibly fetched; authored native source is committed.
3. Open quest/WorldOutLoud. Resolve declared Meta/Unity packages. Run Meta Project
   Setup Tool, inspect OpenXR + Meta Quest support, passthrough and scene permissions.
   Record any required fixes; don't report source import as compilation success.
4. Choose **WorldOutLoud > Generate Quest Scene**. The generator reuses CameraViewer's
   XR rig, binds the real left camera, model/labels, depth raycaster, streamer and
   voice session, and saves Assets/Scenes/WorldOutLoud.unity. Commit the generated
   scene/.meta changes after a successful import. No fabricated serialized scene is supplied.
5. Choose **WorldOutLoud > Build Quest APK**. Output: a timestamped APK under Builds/Recovery/. Existing APKs are never overwritten. Set WORLDOUTLOUD_APK_OUTPUT to a new .apk path to choose an exact output.
   It configures IL2CPP, ARM64, OpenGLES3, Internet permission and disabled optimized
   frame pacing. Minimum Android API is 32, target/compile API is 35. It selects
   GameActivity and declares required passthrough/scene support. Unused hand-tracking
   blocks and optional Vulkan-only subsampled rendering are excluded from this app. Manifest declares headset camera,
   microphone and scene permissions; runtime denial is handled separately.

Batch equivalent:

```powershell
& 'C:\PATH\TO\6000.3.0f1\Editor\Unity.exe' -batchmode -quit -buildTarget Android `
  -projectPath "$PWD\quest\WorldOutLoud" -executeMethod WorldOutLoud.Editor.BuildQuest.Build `
  -logFile "$PWD\evidence\logs\unity-build-private.log"
```

Review/sanitize build logs before committing. The actual APK is at
quest/WorldOutLoud/Builds/WorldOutLoud.apk (ignored). See the dated build report for
its verified identity, permissions, signature, hash and exact stock-safe USB steps.

### Registry download recovery

The Meta registry's Core tarball was truncated in this environment and failed
integrity checks. The scoped registry now covers MRUK only; Core 85.0.0 resolves
from Unity's official registry, which identifies Meta Platforms as its publisher.
The version is unchanged. Unity validates its own distribution checksum; this is
a differently packaged archive, not a claim that its bytes match Meta's tarball.
If the ordinary transfer stalls, close only the stalled Editor after preserving
your work, run `python -m scripts.recover_quest_sdk`, then rerun the existing build.
This Windows helper reuses bounded range downloads, verifies pinned SHA-256 and
Unity's published SHA-1 plus package identity, and preloads only that SDK into the
initialized Unity 6000.3 cache using Node's bundled npm cache library. It does not
restart Unity, touch a headset, or change package validation. Preserve installed
tools and other cached packages. SDK source and binaries remain in ignored Unity
caches; no SDK patch or embedded copy is required.

## Provision and run

Follow [the stock-device boundary](STOCK_DEVICE_POLICY.md) before any device work.
Never change headset firmware, OS settings, security, developer/network settings,
system apps or permissions through ADB. Only the verified org.worldoutloud.quest
package may be installed/updated; retain its data.

Use HTTPS/WSS already trusted by the stock headset. Example backend command:
`python -m uvicorn backend.app:app --host 0.0.0.0 --port 8001 --ssl-certfile CERT --ssl-keyfile KEY`.
Do not install a custom CA on the headset or bypass certificates. If no already
trusted endpoint is available, leave device streaming blocked.
No paid TURN/tunnel is configured. Cross-NAT reachability is not guaranteed.
Authenticated `/api/rtc/config` now supplies shared free STUN settings to all three
peers. `WEBRTC_STUN_URL=` on the backend keeps host-only ICE. STUN is not a relay.

### Development/HIL manual configuration and controls

The following manual endpoint/login/local diagnostics flow applies to development
and HIL builds only. Normal production builds use automatic account authentication
and stable discovery described above, and have no local-mode or endpoint selector.

Copy session.example.json to a private file outside Git. Set server URL, language
en/fr and opt-in voice/image flags. It contains no authentication secret. Provision as session.json under
Application.persistentDataPath, normally Android's app-specific files directory:
`/sdcard/Android/data/org.worldoutloud.quest/files/session.json`. Confirm this on the
actual build. An already available authorized ADB connection is required; do not
change headset developer or networking settings to enable it. Verify the actual
APK identifier/permissions before standard install -r and application-only launch.
Do not commit real session files or log secrets. Private configuration provisioning
is application-scoped only; it cannot change system settings or clear existing data.
With online mode selected, X starts sign-in and the consented camera session.
Enter the email with Meta's keyboard and choose Next. Enter the password,
then choose Done. B cancels. X retries after an authentication error.
The login editor is an Android EditText attached to the existing GameActivity.
Only its requested IME action confirms each field. Focus, visibility and
layout changes are independent of submission. Email and masked password
previews are separate from diagnostics. No credential screenshots should be taken.
Physical confirmation of these controls on Horizon OS is pending.

In local mode A starts the camera. During a local camera session the right
thumbstick button starts the development microphone test, which records in
RAM and plays it back locally; no audio file is saved. Y, while stopped, opens the
normal native keyboard for an HTTPS backend URL and verifies `/api/config` using
normal certificate validation. An overwritten app-private `diagnostics.json`
contains operational metrics only, with no images/audio/tokens or object labels.
B stops. While stopped, click the right thumbstick to toggle local/online mode;
local camera tests never require sign-in. The SDK camera component is created only
after consent and destroyed on stop/pause, avoiding its old automatic-resume race.
Stopping shuts down camera, depth, microphone and publishing and clears/revokes the Auth session. A
restarts after stop; resume from pause requires sign-in/consent again.
Primary thumbstick toggles EN/FR. A head-relative world-space text panel shows status.
Controller UX and accessibility still need real-user testing.

## Scheduling and alignment

- End-of-frame PCA copy uses SDK image timestamp and pose, addressing the documented
  previous-frame hazard of a mid-frame blocking Blit. Camera age is bounded.
- WebRTC publishes the camera RenderTexture continuously; no headset screen capture,
  casting or JPEG-upload loop substitutes for video.
- Inference freezes a separate 640x640 texture, schedules GPUCompute and reads back
  outputs asynchronously. Official outputs are corner boxes/class IDs/scores. Boxes
  are normalized back to source aspect ratio; NMS is class-aware.
- Results older than 350ms and invalid coordinates/confidence are rejected. Native
  context expires after 500ms; server rejects camera clock skew beyond five seconds.
- Each object's 3x3 interior points become camera rays using saved pose and flipped
  image Y. MRUK Depth API hits produce median range; missing hits, >3cm/2deg camera
  motion, range outside .15–8m or depth spread >.5m yield null.
- Depth is **current SDK depth**, not a retained timestamp-synchronized map. Moving
  objects may invalidate association. Output explicitly says approximate current
  depth. No exact RGB-depth synchronization or distance accuracy is claimed.
- Independent routines avoid waiting for inference readback in the video routine.
  Shared GPU/thermal contention can still lower FPS and requires hardware measurements.

## Voice and recovery

Live: enable server ALLOW_GEMINI_LIVE and FREE_TIER_CONFIRMED only after verifying a
free-only account and currently eligible model. Set GEMINI_API_KEY and GEMINI_LIVE_MODEL
server-side, then enable_live_voice in the private headset configuration. No model ID
is hard-coded or claimed to work. PCM16 input is mono 16kHz, output playback is 24kHz.
Server interruption messages and local mic energy clear queued speech. Acoustic echo
cancellation is not implemented in this Unity microphone path; speaker feedback and
natural full-duplex interaction remain NOT-RUN.

Quest authenticates with a validated Supabase user JWT in the first WSS message;
provider key stays on the server. Native metadata, streams, memory tools and provider
resumption are scoped to that user. Provider
resumption handles stay server-side for five minutes; Quest receives an opaque ID.
Live connections last at most 120 seconds with four bounded client connection attempts.
Video publishing reconnects when its Supabase access token refreshes. Expired or
invalid authorization fails closed; no shared-secret or offline identity fallback exists.
These bounds do not make a paid account free. No billing activation is authorized.
Recovery does not replay microphone backlog; a lost turn may need repetition.

Selected server-side stream frames go to Gemini only if both server and headset
opt in to cloud images. Fresh native estimates are separate context, not a claimed
exact match to a particular RTP frame. Historical questions use search_memory.

Voice uses Gemini Live only; see the speech documentation for verified-free provider access and normal microphone permission requirements.

## Device gates

Import/compile original CameraViewer and MultiObjectDetection on the computer first,
then this application. Do not install their separate sample packages on the headset;
only org.worldoutloud.quest is authorized for device installation/testing.
Test permissions, left-eye checkerboard orientation, moving-card live video,
tape-measured ranges, stale/moving detections, missing depth, 10-minute thermal run,
EN/FR speech, echo/interruptions, network recovery and pause/reconsent. Record results
in root evidence/TEST_MATRIX.csv. Source creation and syntax checks are not headset tests.

Desktop-only model check: choose WorldOutLoud > Validate Local Model On CPU, or
use executeMethod WorldOutLoud.Editor.BuildQuest.ValidateLocalModel in the same
batch command. It executes a synthetic zero tensor and checks output shape/type/
confidence contracts. It does not measure detection accuracy or Quest GPU speed.
