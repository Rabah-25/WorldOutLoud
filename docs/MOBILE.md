# Phone installation and use

The React application has a standalone web app manifest and real 192/512 PNG icons.
It reuses the same Supabase Auth, WebRTC, observations, Q&A and EN/FR controls.
The recovery branch also builds `org.worldoutloud.phone` using `powershell -NoProfile -ExecutionPolicy RemoteSigned -File android/build.ps1`. On a phone, open the app, enter the trusted demo HTTPS origin, sign in, give consent and select the rear camera. This hybrid APK runs the actual WebRTC publisher in Android System WebView and handles foreground lifecycle/OS permission prompts. It is not a CameraX implementation. No physical phone publish has been verified. Android tools are now installed;
the separately built Quest APK does not replace the phone deliverable.
The original professor mobile/phone requirement remains in force. A PWA must be
accepted by the professor; a manifest is not proof of physical Android execution.

## USB development, no paid hosting

1. Start the backend on 127.0.0.1:8001 and Vite on 127.0.0.1:5173.
2. Install free Android platform-tools if needed. Enable USB debugging on your own
   phone, connect it, and authorize only your development computer.
3. On the independently authorized Android phone only, run `adb devices`, then
   `adb reverse tcp:5173 tcp:5173`. This forwarding instruction does not authorize
   networking changes on the Quest; follow quest/STOCK_DEVICE_POLICY.md there.
4. Open http://localhost:5173 in Android Chrome. This localhost origin is used for
   camera access. For Wi-Fi instead, supply trusted HTTPS; HTTP LAN camera access
   normally fails. Do not bypass certificate validation.
5. Choose Chrome menu > Install app / Add to Home screen, as offered by that browser.
   Verify standalone launch, sign in, select rear camera, confirm consent, and start.
6. Give camera/microphone permissions only when requested. Select English/French,
   choose local speech or explicitly authorize browser vendor speech, then start speech. A recognized utterance
   is submitted and the result is spoken; typed questions remain available.
7. Stop ends capture and speech. Revoking session consent also stops capture.
   Failed connections stop capture; Start camera performs a fresh authenticated
   negotiation. Automatic reconnect is not claimed. Check the displayed connection.

Browser recognition may use the vendor's external service; TTS locality depends on
installed voices. Local Vosk/Piper is configured and tested with synthesized EN/FR input; select
Local Vosk/Piper for the bounded backend speech path (see SPEECH.md). Neither browser service has been verified with a physical phone.

## Orientation

Front/webcam previews can be mirrored for comfort; analysis pixels stay unchanged.
Rear and Quest sources are unmirrored by default. Only use source corrections for
an actually mirrored/rotated input. Stop/restart after editing. The server unmirrors
source pixels first, then rotates clockwise. Synthetic regression checks cover all
four rotations with and without mirroring. Live relayed video stays the original
media track; source corrections apply to stored analysis, not a re-encoded relay.

No service worker or offline memory cache is installed. Images, tokens and observations
are never deliberately cached by a PWA worker. Closing the app requires signing in
again. No new frontend, paid relay, hosting, Play Store account or TURN server is used.
No cross-NAT reliability or physical Android installation has been established.

Reference: https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable

Official ADB 37.0.1 is installed in ignored tools/android/platform-tools. No phone
was attached during final verification. No native CameraX APK was built or tested.
