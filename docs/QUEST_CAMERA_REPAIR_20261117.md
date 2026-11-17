# Quest camera repair and measured results — 17 November 2026

Actual headset capture now works. The user reported “its working but it is laggy.”
Application diagnostics independently confirmed continuous copies from the official
left passthrough camera and hundreds of completed GPU inferences. This is physical
Quest evidence, not a synthetic video or desktop model check.

| Check | Actual result |
|---|---|
| Stock Android TLS | Quest `/api/config`: Success, HTTP 200 |
| Permissions | Camera and scene authorized through normal application permissions; no ADB grants |
| Camera | Playing; snapshots showed 1,643 then 2,635 copied frames |
| Camera rate | 22.68–23.98 FPS in two actual app snapshots |
| GPU inference | GPUCompute initialized; 186 then 297 completed inferences; accepted fresh results |
| Inference latency | 171.89–180.60 ms in the warm snapshots |
| Inference rate | 1.92–2.96 completions/second in the snapshots |
| Rendering | 33.23–54.17 FPS in the snapshots; SDK logs also show dropped/stale frames |
| Memory | PSS 571,525 KiB; RSS 704,592 KiB during the working baseline |
| Recognized objects | Latest sampled object counts were zero; object accuracy/labels not confirmed |
| Depth | No valid object-associated ranges in the samples; not calibrated |
| Quest publisher/RTP | Not registered for account A during the observation window; 0 received/saved |
| Cross-network video | Not yet verified |

These are individual samples, not averages, percentiles or a controlled thermal study.

## Actual defects and fixes

1. The Quest had no private `session.json`. Only WorldOutLoud's own app-specific
   file was provisioned, without credentials, using the current temporary HTTPS URL.
   A real headset Unity request then passed normal certificate validation. Old Quick
   Tunnel URLs expired: the old dashboard `/api/status` returned HTTP 530/HTML; a
   later tunnel log reported “Tunnel not found.” Neither is a TLS-validation bypass.
2. A captured headset stack pinpointed an assertion in
   `PassthroughCameraAccess.Play`. Disabling the old SDK component on pause allowed
   its automatic resume state to conflict with the app's subsequent enable. The app
   now owns a fresh SDK component for each consented session and destroys it on stop
   or pause. The SDK itself was not patched.
3. The public MaxFramerate setter requires `enabled == false`, even when the
   GameObject is inactive. The factory now explicitly disables the component while
   setting its options, then activates it after configuration.
4. The app requested already-granted permissions on every A press. Logs showed an
   immediate Activity pause, which correctly stopped capture. It now requests only
   missing permissions. The subsequent physical run captured continuously without
   the previous assertion/error.

The panel now reports camera permission/state/count/FPS, GPU initialization and
inference FPS, last error/stack, backend probe and separate publisher status. Local
mode does not depend on backend authentication. While stopped, click the right
thumbstick to select online mode; A then opens normal Supabase email/password
keyboards. Use the same disposable account A as the viewer. Credentials remain in
RAM, never in `session.json` or diagnostics.

## Lag mitigation prepared, not yet measured on the headset

The measured baseline submits a complete GPU graph every inference. The latest
build uses official `Worker.ScheduleIterable` with a yield after 32 GPU layers,
increases the inference interval from .2 to .5 seconds, and filters low scores before
allocating candidate boxes. Confidence and stale-result limits are unchanged. Camera
capture/video routines retain independent schedules. A raw maximum-score diagnostic
helps investigate the currently unconfirmed object labels.

Unity compiled this update and executed the actual frame-iterable CPU model
contract: 8,400 candidates, valid output shapes/types/confidences, 189.08 ms in that
single desktop run. This is not a Quest performance improvement measurement.

Latest local APK: `quest/WorldOutLoud/Builds/WorldOutLoud.apk`, 99,087,584 bytes,
SHA256 `7a96903039ca9f52166c206857602b362547b1e10142a04e8b53311ec69a1c1f`.
Identifier `org.worldoutloud.quest`, ARM64, valid APK-v2 signature with one signer.
The camera/permission repair was installed and tested. This **latest lag-mitigation
APK has not been installed**, because the USB device subsequently disconnected.
The binaries remain ignored by Git.

## ICE, HTTP errors and remaining integration gate

An authenticated `GET /api/rtc/config` supplies the same STUN configuration to
aiortc, Unity WebRTC and the browser. Default: `stun:stun.cloudflare.com:3478`.
`WEBRTC_STUN_URL=` preserves host-only operation. This endpoint contains no TURN
credentials or administrative key. Unsupported TURN configuration is rejected;
no relay, paid service or billing was activated.

A real STUN probe gathered four host candidates and one server-reflexive candidate
in 5.06 seconds. An authenticated disposable-account synthetic RTP experiment with
this shared configuration delivered 417 frames at 320x240 and both peers connected.
It ran on the same computer and is explicitly not Quest or cross-network evidence.
[Cloudflare documents free unlimited STUN](https://developers.cloudflare.com/realtime/turn/faq/).
STUN is not a relay and cannot guarantee traversal of restrictive NAT/firewalls.
Metered TURN allowances have not been treated as a hard zero-spend guarantee.

HTTP errors now include endpoint/status and handle HTML tunnel errors. HTTP 200
HTML challenges cannot create authenticated sessions. ICE/media failure and stream
disconnection have distinct messages. Backend diagnostics distinguish an
authenticated offer, registered video track and first decoded RTP frame, without
logging credentials or SDP. HTTP 409 is preserved when the owner has no live track.

During the account-A polling window the backend still had no Quest publisher. The
user was given B → right-thumbstick click → A and normal native sign-in instructions;
the outcome is pending. The Quest later disappeared from USB ADB. Further app logs,
installation and comparison require reconnecting the normal authorized USB cable.
No wireless debugging or device-setting workaround was attempted.

The temporary tunnel has stopped at its one-hour automatic cap; its hostname must
not be reused. The next active session needs a fresh tunnel and an update only to
WorldOutLoud's private server configuration. All public exposure must stop after
testing. No production Supabase calls or writes were made in these experiments;
the separate disposable backend had cleanup and cloud-image/Gemini access disabled.

Regression results: 67 local Python tests, 15 JavaScript tests, 11 native core checks,
9 C# syntax checks, actual Unity Android build/model/scene/ICE assertions, production
web build, and 3 separately executed real disposable-cloud tests passed. The existing
Starlette/AnyIO deprecation warning remains. Optimized headset FPS, real object
labels/ranges, Quest RTP/viewer video, cross-network video and EN/FR spoken answers
are not established by these results.

Only WorldOutLoud app installations, launches, private configuration and app logs
were used on the explicitly selected device. Data was preserved using `install -r`.
No firmware, bootloader, system partitions, Meta apps, system settings, privileged
ADB commands, certificates or ADB permission grants were used or changed.
