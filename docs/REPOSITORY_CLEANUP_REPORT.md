# Repository cleanup inventory

The cleanup worktree was created from production commit `6a7b8cb35327def1525a2d6a3e23c6a3009ea98c` on `feature/final-ai-network-integration`. Its independent branch is `refactor/worldoutloud-repository-cleanup`. The baseline tracked 662 files and 5,620,496 bytes. Counts represent the contents of the tracked tree before Git compression.

| Classification | Audit decision |
| --- | --- |
| Backend, dashboard, Supabase, Worker and public assets | Keep the working application, package manifests, migrations, account boundary and deploy settings. |
| Quest source and resources | Keep all 101 tracked Quest entries, including the scene, asset metadata, package pins, manifests, build settings and signing configuration. Keep the existing local APKs and model assets. |
| Tests and diagnostics | Keep test suites and CLI entry points. Audit references in CI, Python imports, PowerShell entry points, Markdown, test harnesses and generated file paths. |
| Retired speech and phone technology | The active implementation has no Vosk, Piper, Qwen or CameraX runtime. Keep the environment audit's explicit checks for retired settings, and preserve the original decision/evidence records. |
| Uncertain or conditionally used resources | Keep operator, SDK recovery, hardware acceptance, embedding backfill, and Cloudflare utilities. These may be invoked directly or through scripts and need not be imported by application source. |
| Private and generated output | Leave local environments, backups, logs, caches, assets, models and APKs in place. Extend ignore rules for unmanaged private configuration and signing or build artifacts. |

## Evidence and documentation candidates

The five historical aliases below had matching Git blob IDs and byte counts. Their exact payloads remain at the retained paths. A lookup of all five discarded names found no current source, CI, test, documentation or evidence-matrix dependency. Their alias names are recorded here for traceability.

| Duplicate path | Retained evidence | Bytes |
| --- | --- | ---: |
| `evidence/archive/unagreed-local-provider/test-results/pretest-integrated-process-rtc.json` | `evidence/archive/unagreed-local-provider/test-results/integrated-process-rtc.json` | 2,524 |
| `evidence/archive/unagreed-local-provider/test-results/pretest-integrated-vlm-pipeline.json` | `evidence/archive/unagreed-local-provider/test-results/integrated-vlm-pipeline.json` | 4,535 |
| `evidence/archive/unagreed-local-provider/test-results/pretest-offline-browser.json` | `evidence/archive/unagreed-local-provider/test-results/offline-browser.json` | 1,394 |
| `evidence/logs/live-only-provider-status.txt` | `evidence/logs/final-gemini-provider.txt` | 513 |
| `evidence/logs/live-only-browser.txt` | `evidence/logs/gemini-browser.txt` | 1,678 |

The rolling and dated production observations are kept even when one snapshot currently matches the other. Their roles differ, and a new run can replace the rolling output. The empty Python compile log is kept because the collection script writes it for a successful silent command.

The frame-selection experiment currently writes to `docs/evidence`, and a second script copies that output into `evidence/performance`. The two tracked snapshots represent different timings, so both are preserved. Future runs write directly to the canonical performance location. The original documentation-folder snapshot moves to `evidence/archive/initial-frame-selection/synthetic-selection.json` with its bytes preserved.

Four superseded reports move under `docs/archive`: `FINAL_OFFLINE_INTEGRATION_REPORT.md`, `FINAL_PRETEST_READINESS.md`, `FINAL_GEMINI_ONLY_APK_STATUS.md`, and `RECOVERY_REPORT.md`. Current Markdown links are repaired. Historical machine-generated reports may still record the paths that were present at the time of collection.

## Structure before and after

The baseline had established directories for `backend`, `web`, `quest`, `supabase`, `deploy`, `public`, `scripts`, `tests`, `docs`, and `evidence`. All stayed at their original locations. The README now points to the verified production start and stop procedure. `docs/README.md` groups installation, architecture, API routes, privacy, deployment, testing, and presentation references. `scripts/README.md` groups the existing commands by purpose while their paths stay stable. `docs/archive` holds superseded reports, and `evidence/archive/initial-frame-selection` holds the earlier synthetic capture. The five duplicates removed account for **10,644 logical tracked bytes**. Git already shared their objects, and history is preserved.

Ignore rules now cover local environment variants while retaining all three committed templates. The ignore audit also checked private diagnostics, local database exports, signing keys, and generated Android bundles. No dependencies, models, runtime modules, manifests, device procedures, or production settings were removed.

## Verification

| Check | Baseline | Cleanup |
| --- | --- | --- |
| Python | 225 passed, 6 skipped | 225 passed, 6 skipped |
| JavaScript | 36 passed | 36 passed |
| .NET Quest core | 53 passed | 53 passed |
| Vite production build | Passed | Passed with the same JS, CSS, and PCM AudioWorklet filenames. Chromium loaded and registered the emitted worklet over a local test origin. |
| C# source syntax | Existing check available | 16 files, zero errors |
| Evidence paths | Two distinct tracked selector captures | Earlier capture kept byte-for-byte, new scratch run saved exactly once to the canonical path |
| Local documentation | Original archive links inventoried | 191 relative links checked, zero unresolved |

The first isolated Python run lacked the local face asset and selected a different default Live model in one test. The verified baseline and the final run used the existing checksum-verified YuNet file by absolute path and pinned the active Live model with a non-secret process setting. Nothing from the production environment file was copied into the worktree. Opt-in cloud tests stayed disabled.

All 13 tracked PowerShell scripts parsed. Python sources compiled. A comparison with known local private values found no matches in tracked files or the isolated frontend bundle. The existing university demonstration APK in the original checkout retained SHA-256 `7ea222ddc91c97911a458dcae1546bc0df31ae0ffd65fd1c75d9d987fc07a549`. No Unity Android rebuild, headset install, physical Quest use, or real provider test was performed for this organization change.

The read-only laptop check could not connect to port 8004. No service, tunnel, app, or Supabase state was changed during cleanup. The original operator command remains `.\scripts\start-worldoutloud-live.ps1 -Port 8004`.

## Separate local disk review

These measurements are for the original Windows checkout. Paths are relative to `C:\Users\Lenovo\Documents\VrProject\WorldOutLoud` and sizes sum readable files. This is a future review list. No local artifacts were deleted.

| Exact relative path | Measured bytes | Regeneration and risk |
| --- | ---: | --- |
| `quest\WorldOutLoud\Library` | 11,029,675,934 | Unity can reimport and regenerate it when its editor is closed and required packages/assets are available. A clean import may be lengthy and older package downloads may be unavailable. |
| `node_modules` | 192,745,093 | Reinstall from the lockfile. The cleanup worktree currently reuses this directory, so deletion would also affect that checkout. |
| `.venv` | 571,723,371 | Reinstall from the applicable requirements and pinned interpreter. The live laptop backend and the cleanup worktree use this environment. |
| `tmp` | 6,706,343,951 | Mixed material. Temporary test runs may be regenerable. Active tunnel state, private eligibility evidence, and recovery material must be identified and excluded from any future deletion. |
| `quest\WorldOutLoud\Builds` | 1,792,456,123 | Contains signed APKs and records. Keep the verified demo APK and backups. A rebuild cannot recreate their exact release bytes. |
| `models` | 133,376,375 | Keep pinned local inference assets. Some can be re-fetched where upstream provenance and hashes are available. |
| `dist` | 261,856 | Regenerable, but the production backend may serve this directory. Keep it while the backend is live. |
