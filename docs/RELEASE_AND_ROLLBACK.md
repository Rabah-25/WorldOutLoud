# Release and rollback

Current candidate is a SOFTWARE-VERIFIED milestone with hardware/provider gates. No merge, release tag, production deployment, migration or APK installation was performed during final verification. main and dev remain untouched.

## Reviewed stack

PR1 feature/initial-build -> dev; PR2 recovery/full-project-restoration -> feature/initial-build; PR3 fix/quest-build-verification -> recovery/full-project-restoration; PR4 feature/final-offline-completion -> fix/quest-build-verification. All four are draft and GitHub reports MERGEABLE. No submitted reviews or CI check results were present; all four PRs had zero unresolved review threads. An empty checks list is not green CI. dev is unprotected; ruleset API returned 403 on the current private-repository plan. No paid upgrade or protection bypass was performed. Snapshot: evidence/test-results/release-pr-review.json. Local tests are independent evidence, not teammate approval.

Review covered current consolidated backend/auth/RLS/storage/privacy/media, browser, Quest contracts, dependency/secret scans, scripts, migrations and build instructions. Historical PR2 includes a subsequently removed phone application; do not ship that intermediate tree. Existing model binaries, private settings and APKs are ignored, not recoverable from Git alone. Generated Unity scene IDs, local OVR settings and .vscode changes already present were preserved locally rather than mixed into authored fixes. No force-push/history rewrite.

Safest consolidation after owner/teammate approval: use the latest complete PR4 ancestry as one software milestone, retarget PR4 to dev, inspect its full resulting diff, obtain review, then merge with an ordinary merge commit. This avoids publishing intermediate phone code and preserves earlier commit ancestry. Explicit approval is still required to retarget/mark ready/merge. Proposed commands ONLY, not executed:

```powershell
gh pr edit 4 --base dev
gh pr ready 4
gh pr diff 4
# after required review and explicit owner approval:
gh pr merge 4 --merge
# inspect remote integrated tree; close superseded PRs only after verifying ancestry
```

Fetch and verify dev contains the candidate, phone architecture guard, full regressions and required assets/build provenance before further release. Do not release main or production until applicable acceptance gates pass. If the owner instead chooses dependency-order merges, retarget each descendant after its base merge and verify the final tree after every merge; never blindly squash all stacked diffs.

## APK rollout

Read quest/STOCK_DEVICE_POLICY.md and evidence/test-results/release-quest-apk.json. The separate Release APK must verify as org.worldoutloud.quest, ARM64 IL2CPP, trusted compatible signer and documented permissions. Installed original APK was pulled read-only and its signer matches the candidate signing identity. No user data deletion is authorized. Only after NEW explicit device-update approval use the exact candidate path with:

```powershell
& 'C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Data\PlaybackEngines\AndroidPlayer\SDK\platform-tools\adb.exe' -s 340YC20G7L00MF install -r '<absolute candidate APK from release-quest-apk.json>'
```

No uninstall, -g, pm grant, settings edits or firmware operations. A normal permission dialog belongs to the app. An incompatible update must stop; do not clear data or change the signer. An older protected APK is a recovery artifact, not permission to force downgrade or discard data.

## Service rollback

Ctrl+C stops the launcher-owned backend/tunnel and closes its own disposable user's media session. Keep private configuration unchanged. Local regression rollback is a new git revert commit on the working branch; preserve current changes and private data first. No reset --hard, database reset or destructive migration. For a future separately approved Worker deployment: capture the current deployment/version using the existing free account, stage/test the build, deploy only after approval, and roll back to that captured Worker version if HTTPS/auth/reads regress. No production deployment or rollback was needed here; the existing permanent Worker remains read-only without a permanent FastAPI origin.
