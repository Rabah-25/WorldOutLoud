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
