# Unified architecture verification

The integration branch is `refactor/worldoutloud-unified-architecture`.
The merge has these parents and common ancestor.

| Role | Commit |
| --- | --- |
| Repository cleanup | `d24c0b18c5f9021213d6c2b6ca8f07aba668616b` |
| Dashboard architecture | `47a0641e1d51f9c725d6a31bc56e7039abcded7a` |
| Common ancestor and protected production tip | `6a7b8cb35327def1525a2d6a3e23c6a3009ea98c` |

## Merge resolution

Both branches renamed `web/workspace.jsx`. The unified application retains the
modular branch's `dashboard/src/components/common/WorkspaceGraphics.jsx`.
The remaining modular directories moved into `dashboard/src/`. The relocated
entry point renders the modular application. Router and API tests use the
new paths, and the repository layout test rejects the former duplicate module.
The obsolete top-level frontend paths are absent.

The cleanup branch supplies the four-component layout, evidence archives,
documentation indexes, ignore rules, root build configuration and established
operator commands. The architecture branch supplies six page modules, a
persistent workspace shell, hash routing, shared session hooks, centralized
authenticated requests, and English/French interface copy. The same video
element remains mounted across navigation. Camera and voice actions have
independent cleanup, and sign-out clears both. The root package and lockfile,
FastAPI routes, Supabase code, Quest code, Cloudflare Worker and historical
evidence match the cleanup parent.

Hash routes such as `/#/live-vision` load the static index from Vite, FastAPI or
the Worker asset binding. The browser resolves the fragment. API and WebSocket
paths keep their existing dispatch and need no SPA fallback.

## Final directory tree

The tree lists every tracked directory and the root files. Use `git ls-files`
for the complete tracked file inventory. Local credentials, tools, models and
build artifacts remain ignored.

```text
WorldOutLoud/
|-- .github/
|   `-- workflows/
|-- backend/
|-- dashboard/
|   |-- deploy/
|   |-- public/
|   `-- src/
|       |-- app/
|       |-- components/
|       |   |-- common/
|       |   |-- memory/
|       |   |-- navigation/
|       |   `-- settings/
|       |-- hooks/
|       |-- i18n/
|       |-- layouts/
|       |-- pages/
|       `-- services/
|-- docs/
|   `-- archive/
|-- evidence/
|   |-- archive/
|   |   |-- initial-frame-selection/
|   |   `-- unagreed-local-provider/
|   |       |-- logs/
|   |       `-- test-results/
|   |-- comparisons/
|   |-- dashboard/
|   |   `-- recovery/
|   |-- experiments/
|   |-- hardware/
|   |-- logs/
|   |-- performance/
|   |-- references/
|   |-- screenshots/
|   `-- test-results/
|-- quest/
|   |-- CoreChecks/
|   |-- SourceChecks/
|   `-- WorldOutLoud/
|       |-- Assets/
|       |   |-- Oculus/
|       |   |-- Plugins/
|       |   |   `-- Android/
|       |   |-- Resources/
|       |   |-- Scenes/
|       |   |-- WorldOutLoud/
|       |   |   |-- Core/
|       |   |   |-- Editor/
|       |   |   `-- Runtime/
|       |   `-- XR/
|       |-- Packages/
|       `-- ProjectSettings/
|           `-- Packages/
|               |-- com.unity.dedicated-server/
|               `-- com.unity.testtools.codecoverage/
|-- scripts/
|-- supabase/
|   `-- migrations/
|-- tests/
|-- .env.disposable.example
|-- .env.example
|-- .env.quest-production.example
|-- .gitignore
|-- AGENTS.md
|-- README.md
|-- package-lock.json
|-- package.json
|-- requirements-ocr.txt
|-- requirements-semantic.txt
|-- requirements-test.txt
|-- requirements-vision.txt
|-- requirements.txt
|-- vite.config.js
`-- wrangler.jsonc
```

## Verification

| Check | Cleanup baseline | Dashboard baseline | Unified result |
| --- | --- | --- | --- |
| Python | 225 passed, 6 opted-out cloud tests | Same backend and Python tests as the common ancestor | 225 passed, 6 skipped |
| JavaScript | 37 tests | 40 test definitions, including four router and API tests | 41 passed |
| Quest core and source | 53 core checks and 16 C# source files | Same Quest code and checks | 53 core checks passed, 16 syntax checks passed |
| Local configuration | 17 checks passed | Same configuration checker | 17 passed |
| Dashboard build | Root `dist/` | Modular React build and loopback Chromium fixture | Root `dist/`, including a separately emitted PCM AudioWorklet |

Chromium opened and refreshed all six routes through Vite, the compiled
FastAPI dashboard and the Worker code running with a local asset binding.
English/French rendering, mobile and desktop layouts, PWA icons and manifest,
and the API/asset boundary passed. FastAPI and the local Worker harness returned
non-HTML errors for private API paths and 404 for checked source paths.

The compiled HTTPS fixture exercised WebRTC ICE and video decoding with local
browser peers, receiver recovery after a missing publisher, session persistence
through navigation and browser history, token refresh during active media, and
use of the rotated token. Fixture voice exercised actual AudioWorklet
registration, PCM transfer and playback, and resource cleanup on consent
revocation and sign-out. The browser used synthetic camera and microphone
input, fixture authentication and a fixture Live WebSocket.

Python reported three existing deprecation warnings involving Starlette's
test client and the legacy WebSocket interfaces. The Python and Node
dependency checks, local documentation links and credential scan passed.
The local verification did not deploy a Worker, contact Gemini, run cloud
Supabase integration or perform physical Quest testing.

The signed demonstration APK matched SHA-256
`7ea222ddc91c97911a458dcae1546bc0df31ae0ffd65fd1c75d9d987fc07a549`.
The installed APK was untouched. The parent branches, protected production
branch, backup and recovery refs, stash, private credentials, Supabase
production data and Cloudflare deployment were preserved.

## Start WorldOutLoud

From the repository root, build the integrated dashboard with
`npm.cmd run build`. To use the existing production-account laptop workflow,
run the launcher below. It starts the configured laptop services. Use
**Ctrl+C** in that launcher to stop them normally.

```powershell
.\scripts\start-worldoutloud-live.ps1 -Port 8004
```

For local development, run these in separate terminals and open
`http://127.0.0.1:5173`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
npm.cmd run dev
```

For configuration and recovery details, see the [operator run guide](RUN_WORLDOUTLOUD.md).
