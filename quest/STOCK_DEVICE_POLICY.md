# Stock Quest 3S boundary

WorldOutLoud must remain an ordinary user application on the original Meta OS.
Only `org.worldoutloud.quest` may be installed or replaced. Preserve its existing
data; never uninstall, clear data, or use an automatic permission-grant install flag.

Allowed device operations are discovery, read-only diagnostics, normal application
installation/launch, application logs and tests using official APIs. Camera, scene
and microphone permissions must use normal in-app system dialogs. Denial leaves
the feature unavailable. No ADB permission grants or system-setting workarounds.

Do not root, unlock, flash, remount, modify recovery/partitions/firmware, change
system properties/settings/permissions, disable system packages/security/boundary/
updates, replace Meta apps/launcher, or change networking/developer/accessibility
settings. Do not install certificates or bypass TLS validation on the headset.
An already available, authorized ADB connection is a prerequisite; otherwise device
installation is BLOCKED. An HTTPS endpoint must already be trusted by stock Android.

## Installation gate

1. Inspect the actual APK on the computer with the installed Android SDK's
   `aapt2 dump badging` and `aapt2 dump permissions`. Confirm package is exactly
   `org.worldoutloud.quest`, ARM64 support, and the actual launchable activity.
2. Review the build/deployment scripts for system-changing commands before running.
3. Explain declared permissions: INTERNET/ACCESS_NETWORK_STATE for WebRTC/backend;
   RECORD_AUDIO for consented voice; HEADSET_CAMERA for official passthrough capture;
   USE_SCENE for approximate spatial/depth features. Inspect the merged APK manifest,
   not just source, for any additional permissions introduced by dependencies.
4. Use `adb devices -l` and read-only model/manufacturer information to identify the
   intended Quest. Every subsequent command must target that serial explicitly.
5. Only after verification, use `adb -s SERIAL install -r APK`. Do not add `-g`.
   A signature mismatch is a blocker, not permission to uninstall the existing app.
6. Launch only the verified WorldOutLoud activity with `adb -s SERIAL shell am start
   -n VERIFIED_WORLDOUTLOUD_COMPONENT`. Read only its application logs for debugging.

The standalone official sample APKs use other package identifiers and must NOT be
installed under this authorization. They may be imported/compiled on the computer;
test their supported APIs through the WorldOutLoud application instead.

After each device session record actual commands, permission decisions and results.
Report whether any operation changed firmware, bootloader, system partitions, Meta
apps, privileged state or OS settings. Distinguish the agent's audited operations
from claims about the headset's entire prior history; do not assert factory-stock
provenance based solely on ADB discovery.
