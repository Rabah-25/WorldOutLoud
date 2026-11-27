# Hardware-in-the-loop test runner

The PowerShell entry point uses the real connected Quest and existing local production launcher. No fake frames or API routes are used for physical acceptance.

```powershell
.\scripts\test-quest-hardware.ps1 -Seconds 90
# Local capture diagnostics without backend/provider access:
.\scripts\test-quest-hardware.ps1 -NoBackend -Seconds 90
```

Default serial 340YC20G7L00MF. Checks authorization/model, reads installed APK, validates release receipt hash, ARM64 package and certificate against installed signature, reviews a bounded permission list, and launches only org.worldoutloud.quest. Standard declared permissions cover network, microphone, camera, scene/anchors, audio settings, legacy Bluetooth and app-internal non-exported receiver. `-Update` allows install-r only when the verified release differs. No rebuild, uninstall, data clear, automatic grants or system settings changes.

The backend uses start-worldoutloud-live.ps1. Only a newly written endpoint receipt from this run is accepted; normal TLS, instance and Supabase identity are checked. The app-private configuration is backed up under ignored tmp, current URL applied and image sharing kept OFF. Owner configuration is restored at exit, with no retained test cloud-image consent. Only runner-owned backend stop-file is touched. No production password is requested or embedded, and no service key is sent to any client. Existing normal owner login remains interactive. Unattended staging sign-in is not implemented: the runner currently needs no password and does not invent a staging environment.

Wear headset and use A for local camera, or right-stick online and X for normal email/password login. Accept normal permission dialogs only. Point at a nonpersonal chair/sign. The runner samples timestamped real device diagnostics and PID-scoped logcat for fatal markers. Raw logcat is not saved, preventing accidental transcript/secret export. Crash marker counts are samples, not unique crash totals. Complete dumps and private configuration remain in ignored tmp. It does not programmatically press buttons or bypass permissions.

Only fresh, increasing capture counters with active/ready state receive PHYSICAL TEST PASS for **capture counters**. Launch alone never passes camera. Labels/depth/sign accuracy, actual audible playback and conversation quality require separately witnessed evidence. Missing dimensions or inference-drop measurements remain unavailable rather than estimated. Backend RTP counters are recorded if the runner starts a real backend, but do not alone prove viewer decoding or identify camera contents.

## Real dashboard observer

With a fresh verified HTTPS origin from a successful live run:

```powershell
node scripts/quest-hil-dashboard.mjs https://CURRENT.trycloudflare.com
```

Uses the existing ignored Playwright installation and installed Chrome. Opens a separate private browser profile. Sign in normally and choose Watch Live during the 90-second sample window. No credentials/tokens/DOM text/screenshots/private images are exported. Measures actual video dimensions, decode/drop counters and currentTime. No mocked API routes. Decoding PASS is narrowly frame progression, not scene/sign/AI accuracy. Route-navigation and authenticated production-account identity still need manual confirmation. The observer has not run against a fresh endpoint in this iteration because backend startup is blocked.

## Actual run - 25 November 2026

Connected authorized Quest 3S verified. Installed integrated APK matches SHA256 7d6ba9f7479c6a2ff54bc2397ed2eca4245f1aa63416964cdc4a2ac05f40a923 and certificate 47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5. No install needed. Normal launch and process monitoring passed. No new native source or APK build was required.

Actual backend attempt blocked by LIVE_FREE_RAM_BELOW_3GIB. No stale URL was applied, no fresh tunnel was advertised and no guard was bypassed. Local capture run produced no increasing fresh frame evidence; owner action is required. See evidence/test-results/quest-hil-20261125.json. No image/audio sent to Gemini, no database operations, no headset settings/system changes, no application data cleared. AI, backend RTP and real dashboard acceptance remain blocked/not tested.

Exit status 0 means no failed/blocked checks, 1 a failed check, 2 a blocked check. NOT TESTED checks are explicit and never physical acceptance. All final acceptance requires the complete system to be witnessed, not a zero script exit.

## Startup and monitoring follow-up - 27 November 2026

Startup now reports independent RAM and Gemini eligibility blockers together and marks its owned endpoint STOPPED on shutdown. Regression: 178 Python passed, six skipped. Initial actual startup was blocked by 2.94 GiB available and expired eligibility; after owner closed applications RAM passed at 3.62 GiB. Owner freshly reconfirmed same AI Studio project/key, Free/no billing and unchanged quotas; local fingerprint matched and authenticated metadata reads returned HTTP200 for both selected models. Private receipt renewed using this fresh evidence, without modifying quota values or claiming independent billing verification.

Real production-account backend then started and passed trusted HTTPS/project/instance checks. App-private URL updated, image sharing kept OFF. Actual Quest diagnostic reports HTTPS200 but capture inactive, zero frames/inferences; backend has no authenticated owner publisher. Owner reports login401. Account comparison against the permanent production dashboard is pending; no password requested, account reset or production configuration switch. No physical AI/video acceptance claimed. Temporary URLs are deliberately omitted here because their availability is transient.
