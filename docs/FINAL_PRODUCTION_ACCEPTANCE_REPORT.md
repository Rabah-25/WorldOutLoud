# Production acceptance — 29 November 2026

**PARTIALLY READY.** Real production authentication, tracked Quest camera/GPU
inference, approximate surface depth, RTP, decoded dashboard video and Gemini audio
have been observed. New image persistence is blocked by the unchanged database cap.
Independent distance calibration, physical phone/cross-network acceptance and a
consenting-person face test remain incomplete. Automated fixtures are not those tests.

This dated report supersedes the earlier expired-receipt/stopped-service snapshots
in the historical presentation audit. Work remains on `feature/final-ai-network-integration`;
PR #5 must stay draft. No other PR was merged or modified.

## Actual session evidence and repairs

| Problem | Confirmed finding and correction | Genuine verification / limit |
|---|---|---|
| Cut-off speech | The 128-output-token limit exhausted the provider's thinking/audio budget. Raised to 512 with concise complete-sentence instructions; audio is forwarded before history persistence. | Bounded real provider comparison: 128 produced no audio; 512 produced 106,321 samples. Owner subsequently confirmed complete replies. This is not a measured microphone-to-ear latency result. |
| Fixed image/session exhaustion | HIL sent a lifetime allowance of one image; previous defaults stopped after three. Default consented use now reserves rolling real quota rather than imposing a lifetime count. Explicit finite grants remain finite across resume. | Resumed physical run sent multiple selected images over two reserved audio windows. Owner reported “all good”; real Free-tier throttles are still enforced. No promise of unlimited provider capacity. |
| LIVE_UNAVAILABLE after bursts | The per-arrival-second packet limit rejected valid batched microphone chunks. Replaced by bounded PCM/token buckets and dropped-packet metrics; added continuous audio quota windows. | Contract tests cover batched audio and abuse bounds. Later physical voice run completed without the previous exhaustion failure. Provider 429/network outages still need honest retry behavior. |
| Viewer failed after restart | A native browser timer was invoked with the wrong receiver, causing Illegal invocation. Wrapped timers and retained stale-decoder detection/recovery. | Real Chrome timer regression and two physical publisher restarts: decoded video recovered after 11.08 / 10.74 seconds from start request. |
| Zero/stale Overview | RTP counts are process-local; historical saved observations are persistent. Older UI combined these concepts. Historical voice metrics could also appear active. | Separate capture/transport/processing/storage/viewer cards, measured decoder freshness, explicit voice-active flag and persistent ready count. Tests reject historical-memory-as-live inference. Original session's precise process/restart sequence cannot be reconstructed from the screenshot alone. |
| Detection availability | Partially off-image boxes were discarded; detection waited a full interval after inference; inference sampled a reduced streaming image. | Clip valid edge boxes before NMS, freeze the raw camera texture once per requested inference, and wait only the remaining scheduling interval. Core tests and actual Unity player build passed. |
| Unreliable depth | One background outlier invalidated all samples, and unsupported/empty/discontinuous data had poor explanations. | Require a valid center and majority center-consistent depth cluster; reject outside 0.2–4 m, stale frames and camera movement. Preserve capture pose and one Y flip. Report approximate **surface** distance, not segmented-object ground truth or navigation safety. |
| Production keyboard dependence | Owner explicitly chose a predefined production account. | Normal release uses an ignored private build file, fixed project guard, stable discovery, automatic login/memory/camera/publishing, refresh and reauthentication. HIL is a separate build. Normal first-launch test decoded 721 actual Quest frames through the permanent dashboard without an injected grant. |
| Normal release hid diagnostics | The existing diagnostics Update returned when Debug.isDebugBuild was false. | Removed that guard for safe health/status display and numeric diagnostics; local audio-test shortcut remains development-only. Rebuilt and reinstalled the normal player. |
| Expired identity returned 403 | A real naturally expired token was rejected with 403 and refreshed successfully. Some clients need 401 to initiate renewal. | Normalize only /auth/v1/user denial to AUTH_INVALID/401; keep database/RLS 403 unchanged. Regression tests pass. The original one-hour raw report still says FAILED because its expectation was 401; it was not rewritten as a retest. |
| Launcher RAM duplication | In-process preflight retained CV/aiortc libraries alongside the backend. | Heavy preflight now exits as a separate process. New engine startup still requires 3 GiB; reuse does not require RAM for a second engine instance. No user applications or system settings were changed. |

The original private Visual Memory screenshot is not present in this run's workspace,
so individual grey rectangles were not forensically classified from that image.
Current privacy code uses the verified local YuNet detector and bounded latest-frame
processing. Face-free physical viewer samples and controlled privacy tests are evidence
for the current path, not proof of perfect anonymization or every historical mask.
Privacy was never disabled to improve speed.

## Physical measurements

The earlier resumed run (12:46–12:51 UTC) measured median camera 27.65 FPS,
transport 24 FPS, microphone queue 5.87 ms and output callback wait 308.85 ms,
with zero playback-overflow drops. These are separate stages, **not** end-to-end
spoken-response delay. Detector count advanced to 397; detected/valid-depth counts
reached three. The owner accepted complete speech/visual behavior and requested
further detection/depth/UI improvement.

Real current-camera Vision requests in English/French took 4.259 / 6.998 seconds.
They used actual locally protected frames and preserved owner history. The owner
provided “Alara” and a pink bag as references. Reference-substring checks alone were
not treated as semantic accuracy. An earlier request saw chat instructions; that
initial failed visual test remains separately documented.

The latest normal player was observed with production_mode/authenticated/tracking
true, camera 27.64 FPS, inference 1.97 updates/sec and one valid surface estimate of
1.71 m. This proves a native estimate was produced; **accuracy is NOT TESTED** without
an independently measured distance. The final bounded run's full counts and timings
are in `normal-production-device-20261129-135953.json` and the browser report.

## Production Supabase capacity and preservation

Read-only SQL against explicit project `ggwckgaqubsxaztmgian` established:

- 200 total observations belonging to one owner, 121 ready and unexpired.
- The deployed reserve_observation function counts **all** owner rows and caps them
  at 200; its global cap is 1,000. Checked-in SQL matches these limits.
- Thus 79 records hidden by the current ready/unexpired read still occupy slots.
  This is the application reservation cap, not evidence that paid storage is needed.
- Existing production login/refresh/user verification passed with the ordinary
  authenticated role. No service-role credential is in the app.

All records/images/users/policies/quotas were preserved. Cleanup remains OFF.
No schema migration, record deletion, account reset or quota increase was performed.
New saves cannot succeed while preserving both every record and the unchanged cap.
The dashboard now reports this separately from live media/voice availability.
See `production-storage-capacity-diagnosis.json` for read-only catalog/aggregate proof.

## Normal APK and device operations

Final path:
`quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-20261129-134608.apk`

SHA-256: `2fa35cc9feb3300b9f87fb2ed46c08a59bde5d71bf0670be9f7beb025cf5ccaf`

Signing certificate SHA-256:
`47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5`

Source commit `5b45b83`; Unity 6000.3.0f1, ARM64/IL2CPP, non-development player,
package `org.worldoutloud.quest`, versionName 0.1 / versionCode 1. Build receipt records
the exact input/model hashes. All previous APKs/backups and the original root APK
were preserved. The first new build failed on an Editor/runtime access modifier;
the corrected build and final diagnostics build succeeded. Failed logs remain local.

Device serial `340YC20G7L00MF` was identified as authorized Quest 3S. Operations were
serial-targeted model/package/diagnostic reads, signer/hash/permission comparison,
normal `install -r`, application-only force-stop/relaunch and app-specific configuration
transfer. Installed bytes were pulled back and hashed. No uninstall or data clear.
The final metadata contains no HIL bridge. Temporary HIL login values were cleared;
the intentionally retained production build file remains ignored and account-restricted.

Declared permissions match the existing application: internet/network state, microphone,
HEADSET_CAMERA and USE_SCENE; inherited SDK audio-routing/legacy Bluetooth/anchor
permissions; and the app's protected AndroidX receiver permission. No privileged grant
or permission-bypass command was used. No certificates, firmware, bootloader, system
partitions, Meta applications, unrelated applications or OS settings were changed by
these operations. This does not assert the headset's entire historical provenance.

**The APK intentionally contains extractable account credentials.** Do not share it
publicly. See [production configuration and recovery](QUEST_PRODUCTION_AUTOSTART.md).

## Verification and remaining limits

Latest full suite: 214 Python passed / 6 skipped; 34 JavaScript passed;
33 C# core checks; 13 C# source files syntax-checked; actual
Unity Android player build and signature/package/hash checks passed. Chrome runtime and
authored UI fixtures passed at 390/768/1280 px, including navigation and no overflow.
Production npm dependency audit reported zero vulnerabilities. Source/web secret scan
passed; intentional private APK account inclusion is separately disclosed.

The initial unrestricted pytest command encountered protected historical tmp folders;
the documented tests directory and a new explicit basetemp were used without altering
permissions or deleting old artifacts. Supabase/RLS contract mocks remain mocks; the
new real provider checks were Auth reads and read-only SQL, not destructive RLS tests.

Remaining: independent detection accuracy/edge-object scoring and measured depth;
consenting-person face acceptance; physical phone/touch use; different-network ICE/TURN;
exact microphone-to-ear and glass-to-glass latency; native long-duration refresh-failure
recovery and long soak testing. The production reservation cap blocks new image saves.
Provider/network/Free-tier errors remain possible; no replacement speech engine or
quota bypass was introduced.

## Live operation and delivery

Permanent dashboard:
`https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev`

Start the laptop backend with:

```powershell
.\scripts\start-worldoutloud-live.ps1 -Port 8004
```

The owner explicitly authorized keeping this live session/tunnel running until they
stop it. FastAPI remains on the laptop. Discovery is expiring, renewable and published
through existing Cloudflare authentication, not a public write API. A temporary URL
is never described as permanent or embedded in the APK. No billing was activated.
Local ignored receipts contain current endpoint/owned stop-file paths. Stop the owned
launcher normally to stop its backend/tunnel and clear discovery; the static dashboard
can still offer its limited production reads without claiming live processing.
For the currently agent-started launcher, its own stop-file can be requested from the
project folder without killing unrelated processes:

```powershell
New-Item -ItemType File -Path ((Get-Content .\tmp\live-endpoint.json | ConvertFrom-Json).stop_file) -Force
```

## Final fresh-run addendum

The final normal APK automatically authenticated against the production project.
The corrected observer captured 17 fresh samples without diagnostic errors: median
camera 26.96 FPS, inference 1.99 updates/sec and 201.55 ms, and depth-query 0.35 ms.
Object/valid-depth counts each reached two. RTP increased from 4,809 to 5,840 in this
bounded observation. A separate overlapping real permanent-dashboard run decoded
1,914 frames and preserved its video element across navigation. These are actual
device/RTP/browser measurements, not synthetic test video.

The ongoing Live session reported six selected images supplied, three audio windows,
zero queued client chunks at the last sample, and a first-audio-after-last-voice metric
of 2,546 ms. This metric is not microphone-to-ear latency. Four interruption events
and one dropped client chunk were observed; their intent/cause was not independently
graded. There was no recorded lifetime image-exhaustion error in this run. The owner
answered “all good” after being asked about labels/surface distances and a complete
spoken visual reply. This is qualitative acceptance, not a calibrated distance score.

The first monitor attempt rejected fresh diagnostics because it assumed device UTC
could never be ahead of laptop UTC. A read-only date measurement found approximately
1.57 seconds offset. The observer now accounts for measured clock offset/uncertainty;
neither clock nor the application's own freshness checks were modified. The initial
unsuccessful observer report remains archived rather than being rewritten as success.

Native changes are in APK source commit `5b45b83`; subsequent backend/monitor changes
have their own commits on the same feature branch. PR #5 remains draft. Current
delivery state, code commit and test checks are in the dated delivery JSON receipt.

At the final delivery snapshot, trusted HTTPS/discovery remained healthy and private
reads still rejected anonymous access. The Quest process existed without a fatal
marker, but it was no longer producing fresh RTP/native diagnostics; pause markers
were present. This is not a claim of currently active video. Earlier worn-headset
acceptance remains valid. The owner can resume/reopen WorldOutLoud while wearing it
for automatic production reconnection. See production-delivery-runtime.json.
