> Historical build. The user requested the Meta system keyboard. The custom keyboard has been removed from current source.

# Controller keyboard repair ? 2026-11-18

The first input repair removed automatic submission from the code but did not fix native input:
the user still reported missing text and symbol-layout keys behaving like Enter.
The actual app diagnostic remained at the email editor, with no application error
and no publisher. Successful credential entry was not verified.

The sign-in editor now uses an app-rendered keyboard instead of
`TouchScreenKeyboard`. It uses the already installed Meta SDK's `OVRCameraRig`
controller pose and `OVRInput`, Unity TextMesh and normal application rendering.
No keyboard package, system service, permission, settings change or extra APK is
required. The separate HTTPS configuration editor remains unchanged.

## Controls

- Point the right controller at a key and press its index trigger; hovered keys turn
  cyan. Alternatively move the left thumbstick to select a yellow key and press A.
- Shift changes letter case. 123/ABC changes symbols only. Neither ends editing.
- Back or X removes a character. Space inserts a space. Done or Y closes the field.
- B cancels the whole sign-in. Right thumbstick click recenters the keyboard.
- After closing email: Y opens password; X reopens email. After closing password,
  press A separately to submit. Empty/incomplete fields never reach authentication.

Email is visibly rendered in a private field so typing can be checked. Password
is always masked. The private field is not Session.Status and is never included in
diagnostic JSON, logs, screenshots or stored configuration. No screenshots should
be collected during credential entry. Closing clears the editor's references and
rendered text; credentials exist in RAM only until request construction/cancel.

## Verification boundaries

118 C# checks PASS, including field snapshot/validation, all printable ASCII keys,
backspace, Done, and 123 changing layout without completing or changing text. The
existing disposable account's characters are supported (checked without printing
any credential). The initial keyboard supports printable ASCII only, maximum 256
characters; arbitrary Unicode credential entry is not implemented. Do not change
any account password to accommodate this limitation.

Actual Unity build, APK identity/signature, normal installation and user typing
results are recorded after execution. C# checks cannot establish pointer alignment,
headset readability or successful Supabase sign-in. Camera/inference performance,
Quest RTP, dashboard video, cross-network transport and spoken answers remain
separate test gates. The first repair's local snapshot had stale inference and did
not demonstrate a performance improvement; see QUEST_SIGNIN_20261118.md.

## Actual build and installation

Unity 6000.3.0f1 compiled the source and completed Android ARM64 IL2CPP build in
215.935 seconds. APK at `quest/WorldOutLoud/Builds/WorldOutLoud.apk` (ignored),
99,094,863 bytes; SHA-256
`a998e9fe8093c296b6c8d52bc8191a494c5fd1e709fcc6c55ba0320380af7dec`.
Actual package is `org.worldoutloud.quest`; APK-v2 signature valid, one signer.
Permissions match the inspected prior APK; no privileged declarations were added.
The existing stock-device permission review in QUEST_SIGNIN_20261118.md applies.

Normal `adb -s 340YC20G7L00MF install -r` returned Success. Normal GameActivity
launch returned Status ok, COLD, TotalTime 320 ms, PID 21425. Existing data and the
private disposable HTTPS configuration were preserved; this update changed no
configuration file or headset settings. User-driven typing, pointer alignment,
layout switching and actual Supabase login are pending. Raw build log stays in
ignored `tmp/unity-controller-keyboard-private.log`; no credential screen was captured.

After installation, the package update time and running app PID were verified.
The available diagnostic file still had the prior process timestamp, so it was
not treated as a fresh controller-build Unity initialization result. No fresh
Unity error was logged for PID 21425. Wear/open the app normally to complete the
interactive test; Android launch alone does not prove the keyboard is rendered.
