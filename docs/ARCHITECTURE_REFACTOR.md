# Frontend and backend architecture refactor

Branch `refactor/worldoutloud-next-refactoring` starts at the unified
architecture commit `84f7ea0`. The protected production branch remains at
`6a7b8cb`. The four application areas are still Dashboard, Backend, Quest
and Supabase.

## What moved

| Before | Current organization |
| --- | --- |
| `dashboard/src/app/App.jsx` and `layouts/WorkspaceLayout.jsx` | `App.jsx` owns the hooks, and `components/DashboardLayout.jsx` owns the persistent shell and focus target. |
| Grouped dashboard graphics and nested sidebar, account, and memory components | `components/` contains `Icon`, `Metric`, `Signal`, `Sidebar`, `AccountPanel` and `Observation`. |
| Top-level browser auth, transport and media helpers | `dashboard/src/services/` contains the existing API, auth, WebRTC, audio, Gemini Live, status, detection and viewer recovery modules. |
| Browser worklet, CSS and combined translation file | `worklets/pcm-worklet.js`, `styles/style.css`, and English/French dictionaries in `i18n/`. |
| Custom hash subscription | React Router `HashRouter`, `useLocation`, `useNavigate` and `Link`, with a small adapter for legacy links and focus. |
| `backend/app.py` owned routes, request schemas, model state and processing | The entry point registers lifespan, error handling, middleware and the API router, then mounts root `dist/`. |
| Routes, auth dependencies and validation in the entry point | `api/routes/`, `core/dependencies.py` and `schemas/`. |
| Model initialization, user contexts and lifespan in the entry point | `runtime/user_state.py` owns process state, and `core/lifespan.py` manages the HTTP client, retention loop and shutdown. |
| Inline RTP negotiation, frame handling, text reasoning and search | `services/streaming/webrtc.py`, `services/vision/frame_processing.py`, `services/assistant/question.py` and `services/memory/retrieval.py`. |
| Flat backend modules | Existing vision, streaming, memory, Quest and Gemini modules are grouped by domain. Supabase I/O lives in `repositories/supabase_repository.py`. |

```text
dashboard/
  index.html
  deploy/
  public/
  src/
    App.jsx
    main.jsx
    app/router.js
    components/
      AccountPanel.jsx    DashboardLayout.jsx  Icon.jsx  Metric.jsx
      Observation.jsx     Sidebar.jsx          Signal.jsx
    hooks/
      useAssistant.js     useAuth.js           useBackendConfig.js
      useCameraSession.js useDashboardData.js  usePreferences.js
    i18n/                 en.js  fr.js  translations.js
    pages/
      AssistantPage.jsx   HistoryPage.jsx       LiveVisionPage.jsx
      OverviewPage.jsx    SettingsPage.jsx      VisualMemoryPage.jsx
    services/
      api.js  auth.js  rtc.js  audio.js  gemini-live.js
      detection-source.js  pipeline-status.js  viewer-recovery.js
    styles/style.css
    worklets/pcm-worklet.js
backend/
  app.py
  api/
    router.py
    routes/               assistant.py  auth.py  memory.py  quest.py  streaming.py  system.py
  core/                   dependencies.py  exceptions.py  http_policy.py  lifespan.py
  schemas/                assistant.py  auth.py  quest.py  streaming.py
  repositories/           supabase_repository.py
  runtime/                user_state.py
  services/
    assistant/            alerts.py  answers.py  gemini_policy.py  live.py
                          question.py  reasoning.py  turns.py
    memory/               cleanup.py  embeddings.py  retrieval.py
    quest/                context.py
    streaming/            rtc_config.py  rtc_stats.py  webrtc.py
    vision/               detection.py  frame_processing.py  ocr.py
                          privacy.py  selection_policy.py  vision.py
```

## Session ownership and data flow

The only new direct runtime dependency is `react-router@7.18.7`. Its peer
requirements support React 19.1 and its Node requirement supports the existing
Node 22.20 runtime. HashRouter leaves the HTTP document path at `/`. The six
routes, both observation bookmark formats, history navigation, heading focus,
and the skip link therefore work with the existing static hosting.
See the [HashRouter documentation](https://reactrouter.com/api/declarative-routers/HashRouter).

The root owns auth, data, configuration, preferences, camera and assistant
hooks. Route changes toggle the visible page without changing the owner of
the media resources. The same video element keeps its MediaStream. An
explicit camera stop releases the peer and tracks. Voice stop or consent
withdrawal releases the relevant audio resources. Sign-out invalidates the
session generation and clears both media sessions and private UI data.

HTTP routers validate existing request schemas and resolve the Supabase
principal through shared dependencies. The WebSocket binds the same auth
and repository functions to its application. Supabase Storage and retrieval
use the caller's owner-scoped credentials. WebRTC sends camera video to
aiortc. The per-user relay feeds the privacy-protected viewer and a bounded
frame-processing path. Selected frames pass through OpenCV, OCR, detection
and privacy processing before owner-scoped storage. Current visual evidence
is held in memory separately from archived observations. Gemini receives
eligible, consented evidence through the existing provider guard.

The lifespan owns one pooled HTTP client, its AuthService and the retention
task. The process owns one detector, one optional embedding model and one
shared inference lock. Each active user has separate relay, selector state,
peer set, frame and native metadata, and voice counters. Shutdown cancels
the retention and media tasks and closes peers and the HTTP client. The
existing Live transport stays together so its ordering, session recovery,
audio interruption and quota logic remain in one place.

## Compatibility and verification

| Check | Baseline | Refactored |
| --- | --- | --- |
| Python | 225 passed, 6 skipped | 228 passed, 6 opt-in cloud tests skipped |
| JavaScript | 41 passed | 41 passed |
| Quest core and source | 53 core checks, 16 syntax files | 53 core checks, 16 syntax files |
| Local configuration | 17 passed | 17 passed |
| API contract | 19 HTTP registrations, 1 WebSocket | Same registrations and authentication dependencies, byte-identical canonical OpenAPI schema |
| Vite production build | Root `dist/` and separate worklet | Root `dist/` and same hashed CSS and PCM worklet |

The OpenAPI SHA-256 is
`613f09dba73e0763f3391a1651f343781c7b960c0fe9a9e5739abb285665f623`.
It was generated locally for regression comparison. HTTP documentation and
schema endpoints remain disabled. Fixture tests cover owner isolation,
protected image responses, quota and cancellation handling, and the single
runtime owner. Chromium opened and refreshed all six pages through Vite,
FastAPI and the Worker code with a local asset binding. It also exercised
the PWA assets, English/French rendering, mobile and desktop layouts, token
rotation, observation focus and browser history while media was active.

The compiled HTTPS fixture exercised real local WebRTC peers and a synthetic
camera and microphone. It confirmed PCM ingress and playback before and after
navigation, and separate camera and voice cleanup. The Python RTP test used
encoded video across two Windows processes. It passed two publish/view
rounds, pause and resume, republish, invalid negotiation rejection and
unauthorized access denial.

The signed-out Overview and Live Vision screenshots matched across the
baseline and final build, with zero differing pixels and identical PNG
hashes. One copy of each pair is kept.

- Desktop at 1280 × 900. [Overview](../evidence/dashboard/architecture-baseline-desktop-overview.png) · [Live Vision](../evidence/dashboard/architecture-baseline-desktop-live-vision.png)
- Mobile at 390 × 844. [Overview](../evidence/dashboard/architecture-baseline-mobile-overview.png) · [Live Vision](../evidence/dashboard/architecture-baseline-mobile-live-vision.png)

## Measured performance

| Measurement | Baseline | Refactored |
| --- | ---: | ---: |
| Browser entry JavaScript | 240,968 B | 277,746 B |
| Gzipped browser entry | 77,260 B | 90,279 B |
| Isolated Uvicorn spawn to listen | 2,941 ms | 1,556 ms |
| Loopback `GET /api/config`, median / p95 | 2.77 / 6.71 ms | 1.09 / 2.56 ms |
| Model-enabled initialization, two runs | 1,915.93–2,429.15 ms | 2,082.60–2,113.51 ms |
| Working set after warm model runs | 617.11–617.79 MiB | 617.89–618.11 MiB |
| YOLO and embedding initialization per process | 1 each | 1 each |
| Local processed-frame median across runs | 293.61–294.54 ms | 282.30–318.58 ms |
| OCR median across runs | 71.68–73.00 ms | 65.74–73.37 ms |
| YOLO median across runs | 191.75–195.26 ms | 188.59–214.71 ms |
| Redaction median across runs | 26.38–27.03 ms | 24.94–30.12 ms |

The entry grew by 36,778 bytes raw and 13,019 bytes gzip after adding React
Router. Each HTTP run used 25 requests after warm-up with provider credentials
disabled. The cold-start comparison is one sample per revision. Model tests
ran against the same local pretrained assets in separate Python processes.
Each run measured nine warm passes over the same synthetic 640 × 360 sign.
The frame timings changed direction when revision order was reversed. The
samples are insufficient to infer a speedup or slowdown. Fixture audio and
RTP checks establish behavior. They do not measure physical headset or
provider latency.

## Run and reproduce

From the repository root, use these commands.

```powershell
npm.cmd ci
npm.cmd run build
.\scripts\start-worldoutloud-live.ps1 -Port 8004
```

For development, use `npm.cmd run dev` and
`.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8001`
in separate terminals. Stop the launcher with Ctrl+C.

```powershell
npm.cmd test
node scripts/verify-dashboard-refactor.mjs
$env:PYTHON_DOTENV_DISABLED = '1'
$env:GEMINI_LIVE_MODEL = 'gemini-3.8-live'
.\.venv\Scripts\python.exe -m pytest tests -q
dotnet run --project quest/CoreChecks
dotnet run --project quest/SourceChecks
.\.venv\Scripts\python.exe -m scripts.check_config
```

**NOT RUN** for this branch includes physical Quest acceptance, actual
Cloudflare deployment, live Supabase integration, and real Gemini calls. The
signed Quest APK matched its baseline SHA-256
`7ea222ddc91c97911a458dcae1546bc0df31ae0ffd65fd1c75d9d987fc07a549`.
The deployment configuration, Supabase migrations, and Unity project were
preserved. Existing warnings were Starlette test client and WebSocket
deprecations, plus Rollup's ignored React Router module-level `use client`
directive. The browser and production build checks passed with those warnings.

Local implementation commits are `2b3eb39`, `a02aace`, `261838e` and
`e15a712`. The report and final continuity evidence follow them on the same
branch. No push or deployment took place.
