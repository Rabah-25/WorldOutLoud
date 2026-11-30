# Real account authentication and USB hardware automation

## Authentication investigation - 27 November 2026

Using the owner's locally supplied credentials, all three normal password grants returned HTTP200: permanent production Worker, laptop live backend, and direct Supabase Auth. Each returned issuer host ggwckgaqubsxaztmgian.supabase.co; each token was accepted by that project's /auth/v1/user endpoint. The local linked project, current .env, surviving original-root .env URL and publishable key agree. The Worker itself does not expose its secret key/URL bindings; management inspection was unavailable. Successful same-project signed tokens establish current account/project compatibility without exporting tokens. The earlier browser401 was not reproduced with the exact stored credentials. Its original cause remains unknown; neither a wrong password nor a configuration mismatch is asserted without evidence.

`python -m scripts.hil_auth_probe` performs three bounded real grants. It exports only status, allowlisted provider error code, issuer hostname and token-verification boolean. Tokens/credentials stay in RAM. It never logs response bodies or account names. The ignored .env.hardware-test has only WOL_HIL_EMAIL/WOL_HIL_PASSWORD, restricted by Windows ACL to the current user. Do not put credentials in command arguments, APKs or Quest config. Clear that file after the test and repopulate locally only when needed.

## Dedicated hardware build

`python -m scripts.build_quest_release --hil` creates a uniquely named signed hardware-test APK and a separate hil-quest-apk.json receipt. Existing presentation APKs are preserved. The hardware bridge is guarded by WORLDOUTLOUD_HIL + UNITY_ANDROID + DEVELOPMENT_BUILD. The build flag is supplied only in BuildPlayerOptions.extraScriptingDefines for the explicit hardware build, never persisted in project defines. Normal builds exclude the bridge.

The bridge listens only on headset 127.0.0.1:39991. The test driver uses serial-targeted ordinary USB ADB forwarding, a cryptographic per-launch capability read from this application's private files, bounded commands and a 120-second session deadline. No LAN listener, remote enabling or privileged device operation. The capability is not an account credential. Actual account tokens come from normal Supabase password login on the host and are handed over through the loopback USB channel in RAM. The app checks that JWT against the real authenticated backend before using its existing auth/session pipeline. Camera and microphone still require normal system permissions; no ADB grants. Nothing changes Meta software or OS settings.

`python -m scripts.hil_operate` verifies target model, APK package/ABI/hash, installed-vs-update signer and unchanged permission set, performs only install-r if required, configures the session in RAM, activates the actual camera/publisher and samples both actual app diagnostics and owner-authenticated backend metrics. It stops/restarts twice with new password grants, stops its session and removes only its USB forwarding entry. It does not archive camera images, credentials, transcripts or JWTs. Private reports remain under tmp.

The normal UI remains available. The owner must wear the Quest, approve any normal permission dialog, position a nonpersonal object and confirm audible playback. Camera data and decoded frames are evaluated separately from labels/sign/depth accuracy and spoken-answer quality. Image sharing is OFF by default and requires fresh explicit consent for every test.

The real Chromium observer signs in using credentials delivered through its parent's stdin pipe, without mock routes, screenshots, traces or stored browser profiles. It activates Watch Live, samples actual decoded/drop counters and navigates between real SPA views. Browser decode progression is not proof of sign accuracy or audible output.

Build/run and physical acceptance results are appended after execution; source creation alone is not a headset PASS.

## Completed real physical measurements

- Authorized stock Quest 3S 340YC20G7L00MF: actual camera capture approximately 28-30 FPS, native inference counter advanced, up to two current objects, approximate depths returned in multiple real samples. Counts are counters, not independently scored label/range accuracy.
- Actual Quest publisher RTP and production Storage observations: confirmed. Selected UDP host/host candidate pair on the tested network; different-network/TURN success not claimed.
- Actual authenticated Chromium viewer: 640x480, 1415 decoded frames in the observed completed run, typically22-24 FPS, one dropped browser frame. Real route navigation retained its video element. The previous latest-only raw report was later overwritten by a failed retest; an observed-measurement summary preserves what was read, and new observers archive uniquely named reports.
- Backend redacted viewer track: actual zero mask coverage/no face candidates in sampled object-only frames, approximately28.8ms privacy processing on a reported frame. This does not verify all room false positives or actual-person face protection; controlled fixture results remain separate.
- Real native microphone-to-Gemini audio data and returned audio: confirmed; Unity PCM callback consumed samples; owner confirmed hearing spoken responses but reported excessive latency. No speaker-quality or speech-recognition accuracy score is invented.
- One fresh selected redacted image reached Gemini Live. Two more actual current-frame image requests reached Gemini Vision, EN13.375sec and FR9.172sec, responses/history saved. Exactly three selected test image requests were authorized; further sharing OFF. Live semantic scene accuracy was not accepted. Real owner memory recall returned three evidence records without cloud images.
- Auth comparison: Worker, laptop and direct provider each returned200 with the same verified production issuer. Prior401 could not be reproduced with identical managed credentials; original input/credential failure remains unknown.

## Confirmed repairs and acceptance limits

The automatic viewer restart test exposed a retained stale track. Added bounded retries, track cleanup, five-second decode-staleness recovery and cancellation on Stop/sign-out. An omitted import in this change caused a blank dashboard; a real-browser signed-out smoke test reproduced it, the import was fixed, and the smoke test now passes three widths locally and over the current HTTPS URL. Build/unit success alone had not caught this error. Post-fix physical reconnect acceptance remains pending: later retests encountered inconsistent temporary-host DNS resolution. Do not label the reconnect code physically passed.

Local FastAPI stays running during acceptance. A supervised runner creates/validates a fresh tunnel and performs both device/browser runs without a manual scheduling gap. It monitors the tunnel afterward without stopping the backend, marks failed HTTPS availability accurately and never changes DNS/TLS settings. Public hostnames are temporary; Windows/Python readiness did not always imply that Chromium or Quest DNS had caught up. Readiness is rechecked on each actual client.

`npm ci` now restores pinned playwright-core1.65.1; no downloaded browser is required when the installed Chrome path matches. `node scripts/dashboard-runtime-smoke.mjs ORIGIN` checks actual signed-out JavaScript startup. It uses no mocked routes or private content. `python -m scripts.hil_live_acceptance` runs supervised hardware/browser tests against an existing verified backend on8004. Its default is video-only, so it sends no microphone data or images to Gemini. `python -m scripts.hil_restore_presentation` verifies and restores the existing normal APK with install-r, confirms the bridge is absent from metadata and clears temporary credential values. It never rebuilds or removes app data. All old APKs/backups remain.

The private credential file currently contains empty placeholders, remains ignored/restricted, and must only be populated locally for a future authenticated unattended test. No credential values, tokens, personal images or transcripts were committed. See the final presentation audit for current blockers.

## Reproducible PowerShell entry points

With the existing verified backend already running and a local test credential file populated:

```powershell
.\scripts\test-quest-hardware.ps1 -Automated
```

This advanced mode uses the current receipt's loopback backend and verifies instance/project identity; it does not assume port8004 or start a competing production process. It creates a fresh test tunnel and runs device/browser automation together. It requires the separately compiled --hil APK receipt. NoBackend mode remains diagnostic-only. At the end of hardware testing:

```powershell
.\scripts\test-quest-hardware.ps1 -RestorePresentation
```

Restoration verifies the normal APK and installed signer, updates only WorldOutLoud if needed and clears credential placeholders. The backend is not stopped by restoration. The supervisor owns only its new tunnel and stops that tunnel when its backend stop-file is requested. Public DNS is still an external prerequisite; no supported permission or TLS check is bypassed.

For diagnosing viewer recovery independently of public-client DNS, `python -m scripts.hil_browser_start --local-viewer` uses only the verified127.0.0.1 dashboard (a browser secure context). The Quest still uses trusted HTTPS. This is a same-network test, never a different-network PASS. Later local-viewer attempts authenticated but could not establish a fresh device bridge; operator screen/focus state remained unconfirmed. Read-only exit history showed expected package updates/force-stops, not a newly recorded crash. Do not infer camera failure from a stale diagnostic file or an uninitialized bridge.

Final29 November delivery: normal application restored, development bridge absent, test credentials empty, local backend running, current public temporary hostname unavailable and Gemini receipt expired. Exact per-test statuses and remaining physical acceptance are in the final audit. A fresh real-browser startup check now catches unresolved JavaScript imports that a Vite build alone did not detect.
