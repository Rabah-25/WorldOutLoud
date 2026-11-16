# Real Quest installation and temporary HTTPS test, 16 November 2026

Unity 6000.3.0f1 compiled the updated application and built the ARM64 IL2CPP APK.
The official CameraViewer and MultiObjectDetection scene script checks passed.
The build also executed assertions for offline defaults and rejection of HTTP,
embedded credentials, query strings and fragments in backend URLs.

APK: `quest/WorldOutLoud/Builds/WorldOutLoud.apk` (99,078,848 bytes), SHA256
`8b0412104d2b0742b1231af46a8887b0eabd3a4766b2459dbcf8fdfb1a0a4a4a`.
Actual package `org.worldoutloud.quest`, one valid APK-v2 signer, ARM64 only,
minimum Android API 32, target 35. It remains an ignored local binary.

## Device operations actually performed

The user-authorized USB serial was explicitly selected for every device command.
Its product/model reported Quest_3S. The initial package lookup found no existing
WorldOutLoud installation. Both the original APK installation and diagnostic update
used standard `install -r`, preserving application data. An intervening attempt was
rejected as unauthorized; the user accepted the ordinary USB authorization dialog.
No ADB workaround was used.

Commands, with the private serial replaced by `AUTHORIZED_SERIAL`:

```powershell
adb devices -l
adb -s AUTHORIZED_SERIAL shell getprop ro.product.model
adb -s AUTHORIZED_SERIAL shell getprop ro.product.manufacturer
adb -s AUTHORIZED_SERIAL shell pm path org.worldoutloud.quest
adb -s AUTHORIZED_SERIAL install -r quest/WorldOutLoud/Builds/WorldOutLoud.apk
adb -s AUTHORIZED_SERIAL shell am start -W -n org.worldoutloud.quest/com.unity3d.player.UnityPlayerGameActivity
adb -s AUTHORIZED_SERIAL shell pidof org.worldoutloud.quest
adb -s AUTHORIZED_SERIAL logcat --pid=APP_PID -d -v threadtime
adb -s AUTHORIZED_SERIAL shell dumpsys meminfo org.worldoutloud.quest
adb -s AUTHORIZED_SERIAL shell cat /sdcard/Android/data/org.worldoutloud.quest/files/diagnostics.json
```

The final update returned `Success`; launch returned `Status: ok`, cold activity
launch 522 ms / wait 610 ms. This measures Android activity launch, **not full Unity
readiness**. SDK telemetry separately reported app load time 29.869937 seconds.
Idle app diagnostics showed about 72 render FPS; meminfo showed PSS 436,921 KiB
and RSS 554,944 KiB. These are idle measurements, not camera/inference benchmarks.
The operational snapshot had no captured error and zero copied camera frames.

Actual permissions include camera, scene, microphone, Internet/network state,
normal MODIFY_AUDIO_SETTINGS, legacy BLUETOOTH, Meta USE_ANCHOR_API, and the app's
own AndroidX signature permission. No privileged/system permission was requested.
Permissions were not granted through ADB. A microphone-authorized flag was observed;
it does not prove microphone capture or audible speaker playback.

No firmware, bootloader, partition, Meta application, system setting, system
permission or security configuration was deliberately modified by these operations.
No privileged ADB commands, certificates, uninstall or data-clear operations were
used. Only WorldOutLoud was installed/updated/launched. This audits our actions;
it does not independently certify the device's entire historical firmware provenance.

## Local diagnostic controls and remaining device gates

Missing backend configuration previously prevented local tests. The updated app
allows A to request normal camera/scene permissions and start local capture/YOLO/depth.
B stops; left thumbstick switches EN/FR. X in a local development session records
three seconds in RAM and plays it back, using the normal microphone permission.
Y while stopped accepts a backend URL through the normal native keyboard, checks
HTTPS with normal TLS verification, and stores only non-secret app configuration.

Actual raw camera capture, detected objects, depth accuracy, permission denial,
local microphone/playback, EN/FR spoken interactions and continuous Quest-origin
WebRTC remain NOT-RUN pending the user's in-app actions. No tap/permission/input
was simulated through ADB. No hardware success is inferred from source compilation.

## Temporary network experiment

With explicit user approval, official cloudflared 2026.11.0 was downloaded into
ignored tools and verified against its GitHub release SHA256
`d5c1d82031da6253dcdcff64c944cd0fe063016edeb2e4fd088075fc9bd52d0a`.
A temporary Quick Tunnel exposed only a separate backend bound to localhost:8002.
Its process environment explicitly excluded production settings, administrative keys,
Gemini keys and cleanup. A real login JWT issuer matched the authorized disposable
Free project. Production data was not accessed by this experiment.

The React production build is served from `dist/`, after API routes. Source files,
`.env`, OpenAPI and interactive documentation are unavailable. Private data routes
require existing Supabase user authentication. No TLS verification was disabled.

Actual public HTTPS tests passed disposable sign-in, authenticated private reads,
anonymous rejection, logout, and encoded 320x240 synthetic moving-bar video to a
viewer (104 server frames; both peers connected). Media used same-computer host
ICE; **no different-network success is claimed**. The user independently reported
that the dashboard loads, but their credentials were rejected. Disposable identities
are separate from production. Known test credentials remain in an ignored local
file, never in this report or Git. A personal disposable account is optional and
requires its intended email; authentication is not weakened to permit login.

An earlier test client omitted a video transceiver and received HTTP 500. The
backend now rejects this with 422, covered by a regression test. A restart briefly
returned 502 and another request timed out; the later full run passed. Quick Tunnels
have no availability guarantee. The identified temporary tunnel and isolated test
backend were stopped after the automated tests. No permanent public service was left
running. A later physical-network test needs a new temporary tunnel hostname.

Final regression results: 66 local Python tests passed; the three opt-in real-cloud
tests passed separately against the disposable project; 11 JavaScript and 11 native
core checks passed; nine authored C# files parsed; the web production build passed.
An initial unrestricted pytest discovery encountered ACL errors inside ignored tmp
directories; running the actual `tests/` directory resolved collection without
changing permissions or deleting files. The Browser connector's missing runtime
dependency blocked automatic authenticated-form testing; public rendering and real
authenticated HTTP APIs were verified independently. No credentials were requested
again, printed, committed or captured in screenshots.

Reproduce only against the explicitly isolated disposable backend:

```powershell
npm.cmd ci
npm.cmd run build
# Start a separate loopback backend with disposable-only credentials; cleanup false.
tools/cloudflared/cloudflared.exe tunnel --no-autoupdate --url http://127.0.0.1:8002 --metrics 127.0.0.1:20242
.venv/Scripts/python.exe scripts/verify_disposable_tunnel.py https://YOUR-TEMPORARY-HOST.trycloudflare.com
```

The script verifies disposable authorization/issuer, denied private routes, absent
debug/source routes and real synthetic video. It uses test account B so the human's
account A is separate. It never prints tokens/passwords and never uses production
credentials. It creates ordinary synthetic test sessions in the disposable database.

## Permanent deployment boundary

Building `dist/` before starting the backend now provides one origin for dashboard,
API and WebSocket routes; runtime browser credentials remain in RAM. Build with
`npm ci && npm run build`, install the pinned Python requirements and native OCR,
then run uvicorn behind a publicly trusted HTTPS reverse proxy with WebSocket support.
Mount only compiled dashboard assets; keep environment files outside the web root.

A Quick Tunnel still requires this laptop and has an ephemeral hostname. It is not
permanent hosting. Cross-network WebRTC needs reachable ICE candidates, and often
a UDP/TCP TURN relay. Current clients/server use `iceServers: []`; HTTPS signaling
does not relay RTP/DTLS/ICE. STUN alone cannot solve restrictive/symmetric NAT.
No free permanent compute/TURN allocation or independent-network trial is verified.
Do not claim a free hosting plan can run the models continuously without checking
its memory/CPU/egress, UDP support, sleeping policy and current quota. No paid plan,
domain, TURN service or cloud inference was enabled.

Cloudflare's [TURN FAQ](https://developers.cloudflare.com/realtime/turn/faq/)
currently lists free unlimited STUN and 1,000 GB of TURN allowance followed by
metered charges. A free allowance is not a verified hard zero-spend limit, so TURN
was not activated. Public STUN can help some NATs but is not configured or tested
here and cannot substitute for a relay. A university-hosted public server/relay
could avoid buying hosting if the team already has an authorized allocation; none
has been verified. Dashboard static hosting alone cannot run the Python models
or receive WebRTC media.

References: [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/),
[WebRTC connectivity](https://www.w3.org/TR/webrtc/#connectivity),
[cloudflared official release](https://github.com/cloudflare/cloudflared/releases/tag/2026.11.0).
