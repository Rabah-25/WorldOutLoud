# Recovery, 21 November 2026

The reported deletion was not reproduced at `C:\Users\Lenovo\Documents\VrProject`. The original worktree, Git objects, tracked source and ignored files were still present. `git fetch` and remote branch inspection confirmed `feature/initial-build` at `c01b2548986f744af30ccb714b714b850800159e`. `main`, `dev` and the three student/shared branches pointed to `5223792299445f2e8fcc66dfc44daf6d79dd62b4`. The implementation is on the feature branch, not main. Recovery started in a distinct linked worktree `tmp/WorldOutLoud-Recovered`; the original checkout was not reset or cleaned.

| Origin | Inventory and disposition |
|---|---|
| GitHub / local matching Git objects | Backend, dashboard, Unity sources, authored scene, project/package manifests, migrations, tests, evidence, deployment tooling. Existing PR #1 remains separate. |
| Surviving local files | Signed Quest APK, `.env` and `.env.disposable`, Python environment, npm dependencies, official Unity assets, YOLO, embedding/speech/OCR assets, local build logs. `data/memory.sqlite` (20,480 bytes) left in place pending its separately authorized migration. No private values or Q&A content exported. |
| Other recovery locations | No matching project in the checked Recycle Bin names or the checked local OneDrive Documents path; no local File History configuration found. Two VS Code history indices matched. No previous-version snapshot was verified. These checks do not prove no other deleted or uncommitted files ever existed. |
| Headset | Nothing recovered: two `adb devices -l` checks returned an empty list. No install, pull, launch, setting, firmware, bootloader, system app, partition or permission changes. |
| Regenerated | Local dashboard bundle, hybrid phone APK and tests with synthetic/public-domain inputs. New face handling, scoped memory and demo scripts are changes, not claimed recovered originals. |
| Unavailable | Device-installed APK identity/content and any unrecorded local edits cannot be reconstructed from this evidence. No disk carving or recovery utility installed. |

Only C: was available as a restore destination. A linked worktree and a Git bundle on C: are not protection against physical disk failure. Keep the verified bundle and separate encrypted private backups on another physical medium. Do not add environment files, signing credentials, recordings or old databases to the bundle/repository. If a specific unique file is subsequently identified as deleted, stop writing to the disk and use a different physical destination for recovery.

See [current checklist](PROJECT_COMPLETION_STATUS.md), [Quest/backup manifest](QUEST_APK_RECOVERY_AND_BUILD.md), [network](LAPTOP_HOTSPOT_DEMO.md), [privacy and memory](SESSION_MEMORY_AND_PRIVACY.md), and [demo](FINAL_PRESENTATION_DEMO.md). Use `git log --oneline c01b254..HEAD` for exact change IDs. Recovery branch: `recovery/full-project-restoration`.

Published review: https://github.com/Rabah-25/WorldOutLoud/pull/2 (draft, base feature/initial-build). Source milestones: `13de18d` privacy/memory, `dbf0fb4` phone/demo, `e27f5af` evidence/handoff. PR #1 verified OPEN and draft. No merge.

Verified local backup: `tmp/WorldOutLoud-recovery.bundle` in the original checkout. `git bundle verify` passed. It includes Git history, not ignored private configuration/models/APKs. Store a copy outside C: for disk-failure protection.
