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

## Deep cleanup of the isolated worktree

Worktree: `C:\Users\Lenovo\Documents\VrProject\WorldOutLoud-RepositoryCleanup`.
Branch: `refactor/worldoutloud-repository-cleanup`. Baseline: `fa7b9e3`.

The recursive inventory included hidden files and skipped the shared
`node_modules` junction. File sizes below are Windows checkout lengths. They
exclude filesystem allocation, the common Git object store and the junction's
target. The 103-byte Git worktree pointer is held separately.

| Inventory | Before | After source cleanup and tests, before writing this entry |
| --- | ---: | ---: |
| Tracked files | 661 | 657 |
| Tracked bytes | 5,690,109 | 5,623,446 |
| Untracked, nonignored files and bytes | 0 | 0 |
| Ignored files | 221 | 222 |
| Ignored bytes | 36,930,981 | 37,026,274 |
| Real subdirectories | 90 | 90 |
| Zero-byte files | 3 | 2 |
| Empty subdirectories | 1 | 1 |
| Placeholder-only directories or `.gitkeep` files | 0 | 0 |
| Exact nonempty duplicate groups | 18 | 16 |
| Shell entry points and support scripts | 73 | 72 |
| Dependencies removed | 0 | 0 |

| Removed path | Checkout bytes | Reason |
| --- | ---: | --- |
| `scripts/capture_browser_evidence.py` | 3,878 | Superseded by the documented dashboard QA procedure. The retired script wrote fixed historical filenames and depended on the old development page and controls. Historical captures and provenance remain. |
| `evidence/logs/python-compile.txt` | 0 | Empty output. The structured summary retains the original result. Future quiet runs write their actual exit code. |
| `evidence/test-results/normal-production-device-measurements.json` | 62,220 | Identical Git blob to `normal-production-device-20261129-135953.json`. Links use the dated copy. |
| `evidence/test-results/production-current-visual-acceptance.json` | 952 | Identical Git blob to `production-current-visual-20261129-090951.json`. |

Files totaling 67,050 logical bytes were removed from the checkout. Future
rolling hardware reports are ignored at their established paths. Preserve a
dated snapshot when the results are needed for academic evidence.

The shell execution policy rejected the scoped local cleanup command and the
individual empty-directory removal. Zero ignored files and zero directories
were removed. The baseline audit added one ignored scratch inventory. No
physical free-space gain is claimed. Remaining removable items identified by
the scan:

| Path | Contents |
| --- | --- |
| `docs/evidence` | Empty parent after the earlier evidence move |
| `.pytest_cache` and `backend/__pycache__`, `scripts/__pycache__`, `tests/__pycache__` | One test cache and three Python bytecode caches |
| `dist` | Reproducible Vite output, including five duplicate groups with source assets |
| `quest/CoreChecks/bin`, `quest/CoreChecks/obj`, `quest/SourceChecks/bin`, `quest/SourceChecks/obj` | .NET check output, including 11 duplicate groups and the zero-byte `SourceCh.0ECE7D80.Up2Date` marker |
| `tmp/check-worklet.mjs`, `tmp/deep-clean-before.json`, `tmp/repair-cleanup-doc-links.py`, `tmp/verify-cleanup.py`, `tmp/frame-path-check/evidence/performance/synthetic-selection.json` | Audited scratch scripts, inventory and synthetic output from the cleanup |

The other zero-byte file, `backend/__init__.py`, marks the regular Python
package. The 72 remaining scripts are classified in the [script index](../scripts/README.md).
Explicit operator tools can have no inbound code references. Retained examples
include model and semantic experiments, per-user embedding backfill, Quest
authentication expiry and visual checks, viewer recovery and the Gemini output
budget experiment. No retired speech or phone application implementation
was found. The legacy speech names in `scripts/env_audit.py` are intentional
configuration rejection rules. The optional OCR, embedding, vision and test
requirements serve distinct paths. The protected dependency directories and
Quest assets were excluded from removal. Three pre-existing Unity folder
metadata files refer to folders supplied by package or asset setup and retain
their GUIDs.

### Verification

- Python: 225 passed, 6 opt-in cloud tests skipped. All tracked Python sources compile.
- JavaScript: 36 passed. Vite built successfully, and local Chromium loaded and registered the emitted PCM AudioWorklet.
- C#: 53 core checks passed. The source check parsed 16 Unity C# files with zero syntax errors. Full Unity type checking and Android build were not run.
- Markdown relative targets, Unity asset metadata, Python dependency consistency and credential scan passed. Backend, dashboard, Quest, deploy, Supabase and test source trees were unchanged from the baseline.
- No headset operation, deployment, cloud test, live service restart or production data access was performed.

## Final repository reorganization

Baseline: `c4dfbb175d1fd3738b0143595315358fa58cb104`. Branch:
`refactor/worldoutloud-repository-cleanup`. The local and remote branch tips
matched before the moves.

### Final tracked directory tree

```text
WorldOutLoud/
|-- .github/
|   +-- workflows/
|-- backend/
|-- dashboard/
|   |-- deploy/
|   |-- public/
|   +-- src/
|-- docs/
|   +-- archive/
|-- evidence/
|   |-- archive/
|   |   |-- initial-frame-selection/
|   |   +-- unagreed-local-provider/
|   |       |-- logs/
|   |       +-- test-results/
|   |-- comparisons/
|   |-- dashboard/
|   |   +-- recovery/
|   |-- experiments/
|   |-- hardware/
|   |-- logs/
|   |-- performance/
|   |-- references/
|   |-- screenshots/
|   +-- test-results/
|-- quest/
|   |-- CoreChecks/
|   |-- SourceChecks/
|   +-- WorldOutLoud/
|       |-- Assets/
|       |   |-- Oculus/
|       |   |-- Plugins/
|       |   |   +-- Android/
|       |   |-- Resources/
|       |   |-- Scenes/
|       |   |-- WorldOutLoud/
|       |   |   |-- Core/
|       |   |   |-- Editor/
|       |   |   +-- Runtime/
|       |   +-- XR/
|       |-- Packages/
|       +-- ProjectSettings/
|           +-- Packages/
|               |-- com.unity.dedicated-server/
|               +-- com.unity.testtools.codecoverage/
|-- scripts/
|-- supabase/
|   +-- migrations/
+-- tests/
```

### Moves and reference updates

| From | To | Moved files |
| --- | --- | --- |
| `web/` | `dashboard/src/` | `audio.js`, `auth.js`, `detection-source.js`, `gemini-live.js`, `main.jsx`, `pcm-worklet.js`, `pipeline-status.js`, `rtc.js`, `style.css`, `viewer-recovery.js`, `workspace.jsx` |
| `public/` | `dashboard/public/` | `_headers`, `icon-192.png`, `icon-512.png`, `manifest.webmanifest` |
| `deploy/` | `dashboard/deploy/` | `account-api.mjs`, `cloudflare-worker.mjs`, `quest-discovery.mjs` |
| `index.html` | `dashboard/index.html` | `index.html` |

Git detected all 19 moves. Eighteen kept the original file contents. The HTML
entry point now loads `/src/main.jsx`. Root `vite.config.js` resolves the source,
public and build paths from its own location and rejects an indirect `dist`
target before allowing a build to empty it. The local Vite cache lives in
`tmp/vite-cache`. `wrangler.jsonc` still uses the existing Worker name, asset
binding, Worker-first API paths and root `dist/`. It points at the relocated Worker.

The three updated scripts are `dashboard-qa.mjs`, `publish-dashboard.py` and
`verify-viewer-browser.mjs`. The publish guard checks the relocated dashboard
and the root build configuration, including untracked changes. The publish
command was never run. The updated tests are `account-api.test.js`,
`architecture.test.js`, `audio.test.js`, `auth.test.js`, `deployment.test.js`,
`detection-source.test.js`, `gemini-live.test.js`, `mobile.test.js`,
`pipeline-status.test.js`, `quest-discovery.test.js`, `rtc.test.js` and
`viewer-recovery.test.js`. The architecture regression checks the new layout
and runs an in-memory Vite build to verify the root output destination, HTML
entry and separate AudioWorklet. The existing startup and shutdown procedures
and their commands still apply.

### Verification and preservation

- Python: 225 passed and 6 opt-in Supabase tests skipped. JavaScript: 37 passed.
  Coverage includes the Cloudflare Worker, auth, WebRTC and Gemini Live contracts.
- C#: 53 core checks passed. The source check parsed 16 Unity C# files without
  syntax errors. No Unity build, APK install, headset test, or Gemini provider
  call was performed.
- Chromium opened both the Vite dev server and the compiled FastAPI dashboard.
  The language switch, API forwarding, manifest and PNG icons passed.
  FastAPI served built JS and CSS, returned 401 for anonymous private status
  and returned 404 for checked source and configuration paths.
- Chromium fixtures passed sign-in, consent gating, unavailable viewer status,
  memory search and refresh, detail viewing, cancelled deletion, typed
  assistance and sign-out. A separate Chromium check registered the emitted
  PCM AudioWorklet from the built output.
- The existing demonstration APK was read for SHA-256 verification only.
  Its hash remains
  `7ea222ddc91c97911a458dcae1546bc0df31ae0ffd65fd1c75d9d987fc07a549`.
  The original worktree, protected branch, frontend branch, recovery refs and
  stash were checked. Supabase, the deployed Worker and the installed Quest
  application were outside the test scope. Depth calibration, extended French
  interruption testing and cross-network streaming remain unverified by this work.

### Local inventory and remaining cleanup

Git still tracks 657 files. Tracked directories went from 48 to 49 because
`dashboard/` now contains three relocated directories. The physical scan
counted 90 subdirectories before and 93 after, excluding the shared
`node_modules` junction. The three additions were the dashboard parent and
two local Vite cache directories. The two zero-byte files are
`backend/__init__.py` (the package marker) and the generated
`quest/SourceChecks/obj/Debug/net10.0/SourceCh.0ECE7D80.Up2Date` marker.
`docs/evidence` was the only empty directory in the final scan.

No source file was deleted. The former top-level `web/`, `public/` and
`deploy/` directories were moved. The execution host rejected the scoped
`Remove-Item` command for the empty directory as **blocked by policy**.
The remaining cleanup was left pending, and zero bytes of local disk space
were recovered by deletion. The 261,856-byte `dist/` directory was
intentionally retained as the verified build. The commands below leave it,
the shared dependency junction, private files and Quest build artifacts alone.

#### Manual removal of the remaining local artifacts

Run this in a local PowerShell after closing servers, test runners and
editors using this cleanup worktree. Each target is explicitly named.
The helper checks the Git branch, repository boundary, tracked files,
reparse points and process command lines before removing items.

```powershell
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\Lenovo\Documents\VrProject\WorldOutLoud-RepositoryCleanup'
Set-Location -LiteralPath $root
$rootItem = Get-Item -LiteralPath $root -Force
if ($rootItem.FullName -ne $root -or ($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
    (git branch --show-current) -ne 'refactor/worldoutloud-repository-cleanup') {
    throw 'Unexpected cleanup worktree'
}
$active = @(Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -ne $PID -and $_.CommandLine -and
    $_.CommandLine.IndexOf($root, [StringComparison]::OrdinalIgnoreCase) -ge 0
})
if ($active.Count) { throw 'Close processes using this worktree first' }
$tracked = @(git -c core.quotepath=false ls-files)
if ($LASTEXITCODE -ne 0) { throw 'Could not read tracked files' }
$prefix = $root + '\'

function Get-SafeItem([string]$relative) {
    $path = [IO.Path]::GetFullPath((Join-Path $root $relative))
    if (!$path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Outside the worktree: $relative"
    }
    for ($ancestor = $path; $ancestor -ne $root; $ancestor = Split-Path -Parent $ancestor) {
        $entry = Get-Item -LiteralPath $ancestor -Force -ErrorAction SilentlyContinue
        if ($entry -and ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Reparse point: $ancestor"
        }
    }
    $entry = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    if ($entry) {
        $repoPath = $path.Substring($prefix.Length).Replace('\', '/')
        if ($tracked -contains $repoPath) { throw "Tracked path: $repoPath" }
        $entry
    }
}

function Get-RemovalList([string]$relative, [switch]$GeneratedTree) {
    $entry = Get-SafeItem $relative
    if (!$entry) { return }
    if ($entry.PSIsContainer) {
        $children = @(Get-ChildItem -LiteralPath $entry.FullName -Force)
        if (!$GeneratedTree -and $children.Count) {
            throw "Unexpected content: $relative"
        }
        foreach ($child in $children) {
            Get-RemovalList "$relative/$($child.Name)" -GeneratedTree
        }
    }
    $relative
}

function Remove-CleanupItem([string]$relative, [switch]$GeneratedTree) {
    foreach ($name in @(Get-RemovalList $relative -GeneratedTree:$GeneratedTree)) {
        $entry = Get-SafeItem $name
        if ($entry.PSIsContainer -and @(Get-ChildItem -LiteralPath $entry.FullName -Force).Count) {
            throw "Directory is not empty: $name"
        }
        Remove-Item -LiteralPath $entry.FullName -Force
    }
}

Remove-CleanupItem 'docs/evidence'
Remove-CleanupItem '.pytest_cache' -GeneratedTree
Remove-CleanupItem 'backend/__pycache__' -GeneratedTree
Remove-CleanupItem 'scripts/__pycache__' -GeneratedTree
Remove-CleanupItem 'tests/__pycache__' -GeneratedTree
Remove-CleanupItem 'quest/CoreChecks/bin' -GeneratedTree
Remove-CleanupItem 'quest/CoreChecks/obj' -GeneratedTree
Remove-CleanupItem 'quest/SourceChecks/bin' -GeneratedTree
Remove-CleanupItem 'quest/SourceChecks/obj' -GeneratedTree
Remove-CleanupItem 'tmp/vite-cache' -GeneratedTree
Remove-CleanupItem 'tmp/check-worklet.mjs'
Remove-CleanupItem 'tmp/deep-clean-before.json'
Remove-CleanupItem 'tmp/repair-cleanup-doc-links.py'
Remove-CleanupItem 'tmp/verify-cleanup.py'
Remove-CleanupItem 'tmp/frame-path-check/evidence/performance/synthetic-selection.json'
Remove-CleanupItem 'tmp/frame-path-check/evidence/performance'
Remove-CleanupItem 'tmp/frame-path-check/evidence'
Remove-CleanupItem 'tmp/frame-path-check'
Remove-CleanupItem 'tmp'
```
