# Quest sign-in repair ? 2026-11-18

The user reported that the native keyboard skipped email and submitted while
switching the password keyboard to its numeric/symbol layout. The original flow
advanced automatically on `TouchScreenKeyboard.Status.Done`, then read the email
from the earlier keyboard object after opening the password keyboard. This was
unsafe with Android's shared keyboard buffer and transient native keyboard states.

The revised flow snapshots each field separately in RAM, waits for a stable closed
keyboard, and never submits from a keyboard status transition. X edits email; Y
edits password; a fresh A press with the keyboard closed confirms sign-in. Missing
email/password prevents any request. B cancels using the existing session generation
guard. Password spaces and symbols are preserved. Credentials are never displayed
in status diagnostics, written to disk, or included in logs.

## Verification

- Unity 6000.3.0f1 Android ARM64/IL2CPP build: PASS.
- APK: `quest/WorldOutLoud/Builds/WorldOutLoud.apk` (ignored).
- SHA-256: `50b19114887bb4946ece6380f7bbcdc85f0e0fcd71e9717bba6c5462c1781b7e`.
- Actual package: `org.worldoutloud.quest`; min API 32; target 35; ARM64.
- APK Signature Scheme v2: PASS, one signer.
- C# CoreChecks: 17 PASS, including six input snapshot/validation checks.
- Python: 71 PASS, 3 credential-dependent cloud checks SKIP.
- JavaScript: 19 PASS; Vite production build PASS.
- Native keyboard layout switching and successful Quest login after this change:
  NOT-RUN pending physical user interaction; the verified update is installed.
- Positive production memory search: NOT-RUN; user reports database empty. No
  production observations were inserted to manufacture a retrieval result.

The root-wide pytest invocation encountered protected ignored temporary directories;
`pytest tests -q --basetemp tmp/pytest-auth-input-20261118` passed. Vite required
ordinary host filesystem access outside the restricted tool view. Unity private
build log: `tmp/unity-auth-input-private.log`; not committed because editor logs can
contain machine/license details.

Permissions inspected in the actual APK: INTERNET, ACCESS_NETWORK_STATE,
RECORD_AUDIO, HEADSET_CAMERA, USE_SCENE; dependency declarations MODIFY_AUDIO_SETTINGS,
legacy BLUETOOTH, USE_ANCHOR_API, and the app's own signature receiver permission.
MODIFY_AUDIO_SETTINGS supports ordinary app audio routing, not authorization for
ADB/system configuration changes. No privileged permissions were introduced.

## Physical regression procedure

1. Use the verified, data-preserving normal APK update for the explicitly authorized
   Quest serial, following `quest/STOCK_DEVICE_POLICY.md`.
2. Select online with right thumbstick; A opens sign-in. Use disposable account A
   from the existing ignored local credentials file, never the production account.
3. Enter email and close its keyboard. X reopens email if needed. Y opens password.
4. Switch repeatedly between alphabetic and 123/symbol layouts while typing `@` and
   other symbols. There must be no HTTP login attempt and no automatic next field.
5. Close the password keyboard. Press A once separately to submit. Missing fields
   must remain local and must not produce an HTTP 401.
6. B cancels. Restart sign-in and verify canceled input is not retained.
7. After actual authentication, check camera capture, publisher registration and
   real RTP separately. Neither an APK build nor HTTP 200 proves those features.

## Device operations in this session

The previous optimization APK was normally updated and launched before this input
repair. The rebuilt input-repair APK passed identity/signature checks; its USB
installation initially waited for the normal authorization dialog after Unity
exited. No uninstall/data clearing, system setting or permission changes, privileged
ADB operations, firmware/bootloader/partition operations, certificate installation,
or Meta app modifications were performed by the agent. Updated installation and
runtime results must be recorded below only after observed execution.

### Installed input-repair update

Normal `adb -s 340YC20G7L00MF install -r` returned Success. Only the app-private
`session.json` server URL was changed, with the prior file backed up locally;
other fields were preserved. Normal GameActivity launch returned Status ok,
COLD, TotalTime 456 ms. PID 19981 produced actual stock-TLS `/api/config` Success,
HTTP 200; GPUCompute ready; no last application error. Camera and stream were
stopped pending consent. This verifies startup/connectivity, not native input,
recognition, depth or media delivery. No system operation or data clearing occurred.

An actual later local-mode snapshot showed 325 copied frames and 13 completed GPU
runs, but camera FPS ~1.00, inference 415.17 ms and stale-result rejection. Render
FPS was 66.39, latest objects/depths zero. This does not verify a performance
improvement; scheduling latency needs further investigation without relaxing the
freshness guard. The next online-mode snapshot reached the email keyboard with no
application error and stream stopped; complete typed input/login still awaits user.
The completed production preview tunnel was stopped. The disposable tunnel remains
bounded for the pending interactive input test and must stop when that test ends.

### Superseded native input attempt

The user subsequently reported that text still felt lost and 123 still behaved like
Enter. The native input repair therefore FAILED its physical usability check; no
successful native sign-in was established. It is replaced by the compiled and
installed app-controller keyboard documented in QUEST_CONTROLLER_LOGIN_20261118.md.

### Current Meta keyboard build

The final app uses Unity GameActivity. The installed Meta XR Core 85
AndroidCompatibility rule marks this entry point required on Unity 2023.2 and
later. A desktop trial of Activity triggered this rule. The final APK declares
the Meta system keyboard overlay. Email and masked password previews use the
app's TextMesh, separately from diagnostic status. Explicit X/Y field selection,
Y acceptance after the overlay returns focus and a fresh A submit are required.

The reported [Unity input issue](https://discussions.unity.com/t/oculus-quest-mobile-input-view-missing-incorrect-key-input-when-using-standard-keyboard-type/1697898)
covered a 2D app. The [Quest developer report](https://communityforums.atmeta.com/discussions/Questions_Discussions/quest-system-keyboard-input-box-is-gone-on-the-new-gameactivity-entry-point-unit/1345610/)
describes a missing preview with GameActivity. Neither demonstrates the cause
of 123 closing on this device. The official [Meta keyboard overlay page](https://developers.meta.com/vr/documentation/unity/unity-keyboard-overlay/)
returned no readable text during review. The integration settings were checked
against the source of the installed SDK.

20 C# checks passed. Unity built the Android APK, verified signature, package
identity and permission checks passed, and normal install -r and cold launch
succeeded (353 ms). SHA-256 388a6fcab87b53cf8e33ec59762ea6aaa6dd3fceff0fff08f9b72e825a8b44be.
Disposable HTTPS login was checked from the host. Physical layout switching,
preview behavior, cancel/reopen and successful headset sign-in await user testing.

### November 19 native editor-action test build

The user physically reproduced the password !123 failure on the previous build.
There was no trace identifying which event Horizon generated. The earlier
TouchScreenKeyboard visibility and status checks cannot attribute a key press.
The current build uses Android EditText in the existing GameActivity to request
Meta's system keyboard. A valid email Next action and nonempty password Done
action continue the flow. Neither focus loss nor visibility drives a transition.
X initiates online login. The right stick runs the local audio test during capture.

APK SHA-256 cee0521f60d797816f17b38c5413729349c1645ddeff15c15d96eca0c1b0a3d8.
Compiled Android ARM64, checked native editor in DEX, signature and permissions,
updated only org.worldoutloud.quest with install -r and cold-launched in 346 ms.
Regression counts: C# 20, JS 19, Python 71 passed and 3 skipped. Disposable
authentication checked over HTTPS from the host. Actual IME delivery of Next
and Done, symbol switching, headset login and camera publishing require the
wearer's physical test. No data clearing, system modifications or screenshots.

The initial native editor build returned "Keyboard unavailable" on the physical
Quest while online and connected to /api/config (HTTP 200). Its showSoftInput
request was rejected. The revised editor uses a focusable app Dialog hosting
EditText and requests the system IME when the window receives focus.
Final APK SHA-256 34e6d234e33095b5a2c053289ddc5ccc5e54be45524de466dd5537bf6e7d13b6.
Unity compilation, normal verified update and cold launch (506 ms) passed.
Physical typing and successful publisher startup are pending user interaction.
