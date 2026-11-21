> Current integration (22 November 2026): [functional completion](FINAL_FUNCTIONAL_COMPLETION.md) supersedes the dated release snapshot below. PASS121 Python/26 JavaScript/25 Quest core checks, actual Unity ARM64 build, signed Integrated APK; physical acceptance remains pending. Real model results are tracked separately from evidence-only and mocked-provider tests.

> Current final verification (21 November 2026): [release report](FINAL_RELEASE_REPORT.md) and [complete requirements matrix](FINAL_REQUIREMENTS_MATRIX.md) supersede earlier snapshots below. Final hardware acceptance is pending; historical success does not verify the new APK.

Final build PASS: Unity6000.3.0f1, actual player exit0, unique Release APK, signer matched installed original. See release-quest-apk.json and FINAL_RELEASE_REPORT.md. No license reset/upgrade was needed; existing Hub client1.19 licensing works. Deprecated Inference Engine dimensions warnings remain nonfatal.

# Latest successful offline build - 21 November 2026

Unity6000.3.0f1 legitimately compiled and built the current Quest source (ARM64 IL2CPP); exit0, Build Finished Result Success. Output `Builds/Recovery/WorldOutLoud-offline-20261121-173023.apk`,99,107,616 bytes, signature/package/hash verified in [artifact report](../evidence/test-results/offline-build-artifacts.json). Original preserved; nothing installed. Five added lifecycle checks reject old frames/inference after stop/restart; existing keyboard integration unchanged. [Build summary](../evidence/logs/offline-unity-summary.txt). No license activation/reset or Android tooling repair was repeated. Earlier entitlement/unsupported-target failures below are historical, superseded by actual player builds.

---

# Current diagnosis ? existing Unity Personal entitlement

## Verified result

Unity 6000.3.0f1 successfully built the real Android ARM64 IL2CPP APK. `Build Finished, Result: Success` and process return code 0. New output: `quest/WorldOutLoud/Builds/Recovery/WorldOutLoud-20261121-163047.apk`, 74,351,924 bytes, SHA-256 `30be28a2ce9ccb2ef8ef7c0788aaac110b8635e81aba081589560f5d2ce96f2f`. Package `org.worldoutloud.quest`, version 0.1/code1, target35/min32, launchable `com.unity3d.player.UnityPlayerGameActivity`. Android apksigner verification passed; signer certificate SHA-256 `47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5` matches the preserved original. No installation or replacement was performed.

The Android unsupported-target error disappeared after legitimate Personal entitlement resolution through Hub's current client. Native IL2CPP/Clang, GLES3/Burst and Gradle packaging completed using the installed modules. No separate Android installation defect was observed, and no SDK/module reinstall or package upgrade was needed. The evidence supports earlier client/session state as the blocker; it does not isolate a particular private cache record or prove a general defect in client 1.17.4.

## Existing Personal license: entitlement diagnosis

The owner confirmed Hub 4.0.1 displays Unity Personal activated October 1, 2023. This is an existing-license interoperability problem, not instructions to acquire another license.

Read-only Hub `doctor --json --check-network` confirmed a signed-in, resolvable keyring session with unexpired access/refresh slots, one discovered 6000.3.0f1 install, and an Editor IPC listener. Hub, its Licensing Client and the new Editor all run as the same Windows user. No evidence of a Windows-user mismatch. Private reports are not published.

Failed earlier batch: no existing licensing pipe, so the Editor launched its bundled client 1.17.4. The pipe handshake succeeded, but entitlement requests returned 404/zero matches. Current Hub-owned client is 1.19.0. A fresh direct interactive Editor connected to it and resolved Personal / Assigned / Unlimited. Fresh batch mode then connected to the same current client and also resolved Personal; editor compilation passed. This isolates the failure to the earlier client/session state. It does not establish which internal cache record caused it, and no cache or license file was edited to force the result. The Editor still warns its own access token is unavailable; entitlement resolution nonetheless succeeds.

Hub launch was explicitly attempted using its supported `--projectPath`: Hub refused because this restored project's path is not registered (Projects list empty). Thus a successful launch **through Hub's Projects UI** has not been claimed. Direct interactive licensing and direct batch licensing are independently verified. Add the existing project from disk to Hub, then open it with the pinned editor; do not create a new project. The diagnostic direct Editor was normally closed before batch. No license return, sign-out, credential replacement, service restart, paid service or license bypass.

AndroidPlayer includes its platform extension DLL (573,440 bytes), SDK platforms 34/35/36, build tools 36.0.0, NDK 27.2.12479018 and OpenJDK 17.0.9. These components were already installed. The licensed build passed player preprocessing and the full Android build, resolving the prior unsupported-target failure. No module reinstall or editor upgrade is justified merely by the earlier entitlement failure.

Reproduction: leave the signed-in Hub and its legitimate client running, then use the unique-output build command above. Inspect `tmp/quest-verification/licensed-build.log` for client 1.19.0 and successful Personal entitlement resolution before interpreting Android errors. Official guidance: https://docs.unity.com/hub/manage-license .

## Historical failure and safe build command

# Quest build follow-up — 21 November 2026

Executed from permanent `C:\Users\Lenovo\Documents\VrProject\WorldOutLoud`, branch `fix/quest-build-verification` based on recovery `1d936d5`. Original and recovery worktrees retained.

Unity 6000.3.0f1 (ProjectVersion pin), Hub 4.0.1, Android modules/SDK/NDK/OpenJDK exist. Current Licensing Client returned 404 and zero matching free entitlement groups for `com.unity.editor.headless`. Headless import and C# editor compilation completed. CPU YOLO contract passed with 8,400 synthetic candidates; official CameraViewer and MultiObjectDetection scenes had no missing scripts; session HTTPS and consent checks passed. Android player preprocessing then reported `Error building player because build target was unsupported` and `Build Finished, Result: Failure`. Actual process exit 1. No new APK exists. This demonstrates a licensing blocker, but does not prove there is no separate Android target issue after licensing is fixed.

No license deletion, server manipulation, paid activation or arbitrary package upgrade. The Computer Use helper failed twice (`native pipe unavailable`); current Hub sign-in/Personal UI state could not be confirmed. Required user action: open Unity Hub → Settings → Licenses, sign in, verify/activate an eligible free Personal license, review the terms, then report its status. Follow https://docs.unity.com/hub/manage-license . Personal activation is through Hub; do not use manual license-file or password-in-command workarounds.

BuildQuest now writes to a timestamped `Builds/Recovery/` output by default and refuses any existing output path. Explicit fresh path:

```powershell
$env:WORLDOUTLOUD_APK_OUTPUT="$PWD\quest\WorldOutLoud\Builds\Recovery\WorldOutLoud-new.apk"
& 'C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Unity.exe' -batchmode -quit -buildTarget Android -projectPath "$PWD\quest\WorldOutLoud" -executeMethod WorldOutLoud.Editor.BuildQuest.Build -logFile "$PWD\tmp\quest-verification\unity-build.log"
```

Inspect Unity's BuildReport as well as exit code. Existing original stays `Builds/WorldOutLoud.apk`, SHA-256 `34e6d234e33095b5a2c053289ddc5ccc5e54be45524de466dd5537bf6e7d13b6`. Sanitized build evidence: `evidence/logs/quest-followup-unity.txt`; full local log stays ignored.
