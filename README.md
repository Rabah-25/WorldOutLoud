# WorldOutLoud

**See through AI. Understand through sound.**

WorldOutLoud is an English/French university project for describing a scene and recalling earlier observations. The Meta Quest 3S is the native camera and voice client. Android phones and computers use the responsive React dashboard in a browser.

- View a consented Quest or browser camera stream in an authenticated dashboard.
- Ask about the current scene, read signs, or search earlier observations by text, time, session, or meaning.
- Use Quest object labels and approximate Meta depth where the sensor has a valid measurement.
- Use Gemini Live for spoken conversation and Gemini Vision for selected, privacy-processed images when enabled.

## Architecture

Quest passthrough or browser camera → WebRTC → laptop FastAPI/OpenCV → face redaction and frame selection → YOLO/Tesseract → private Supabase Storage and PostgreSQL. Supabase Auth and ownership checks protect streams, observations, and conversation history. Gemini runs through the backend under the verified Free-tier guard. The headset also runs YOLO and projects camera coordinates into Meta environment depth. [Architecture](docs/ARCHITECTURE.md)

## Repository structure

| Application component | Purpose |
| --- | --- |
| `quest/` | Unity project, Meta dependencies, bootstrap and .NET checks |
| `supabase/` | Schema migrations, owner-scoped policies, and retention procedures |
| `backend/` | FastAPI, WebRTC processing, privacy, OCR, vision, and Gemini |
| `dashboard/` | React and browser media code in `src/`, PWA assets in `public/`, and Cloudflare Worker modules in `deploy/` |

`scripts/` contains operator commands, diagnostics and experiments. `tests/`
and `.github/` contain regressions and CI. `docs/` contains setup and presentation
guides, and `evidence/` holds measurements and archived results.

## Install for local development

On Windows, install Python 3.12 and Node.js 22. Use .NET 9 for the Quest core checks and the pinned Unity/Android toolchain when building the headset app. From the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-test.txt
npm.cmd ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m scripts.fetch_privacy_assets
```

Configure an authorized Supabase project and account using [Supabase setup](supabase/README.md). For local OCR, install `requirements-ocr.txt` and run `python -m scripts.fetch_local_assets` to fetch the checksum-pinned English/French language files. Follow [the Quest guide](quest/README.md) for the pinned Meta and YOLO assets, Unity compilation, and signed APK instructions. Install only a verified WorldOutLoud APK under the [stock-device policy](quest/STOCK_DEVICE_POLICY.md).

Run `npm.cmd run build` from the repository root. Vite builds
`dashboard/index.html` into the repository-root `dist/` directory, which
FastAPI and Cloudflare serve. Rebuild after changing dashboard sources.
The [dashboard architecture](docs/DASHBOARD_ARCHITECTURE.md) describes its six
bookmarkable routes and how camera and voice sessions persist across pages.
The [architecture refactor report](docs/ARCHITECTURE_REFACTOR.md) describes the
FastAPI routers and services and records the baseline and compatibility checks.

## Start and stop

For the configured laptop and existing production account:

```powershell
.\scripts\start-worldoutloud-live.ps1 -Port 8004
```

Leave the laptop running. Open WorldOutLoud on the Quest, then sign into the [dashboard](https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev) with the same account and choose **Live Vision → Watch live**. Press **B** on Quest to stop the headset session. Use **Ctrl+C** in the launcher terminal to stop the laptop services it started. [Run, recover, and stop WorldOutLoud](docs/RUN_WORLDOUTLOUD.md)

For frontend and backend development, run the following in two terminals and open http://localhost:5173. Use authorized development or disposable credentials when running tests that may write data.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
npm.cmd run dev
```

## Verify and review

```powershell
$pytestTemp = Join-Path $env:TEMP ("WorldOutLoud-pytest-" + [guid]::NewGuid().ToString("N"))
.\.venv\Scripts\python.exe -m pytest -q tests --basetemp $pytestTemp
npm.cmd test
npm.cmd run build
dotnet run --project quest/CoreChecks
dotnet run --project quest/SourceChecks
```

Cloud integration tests are opt-in. Use a disposable project for authorized fixture writes. See the [docs index](docs/README.md), [script guide](scripts/README.md), [acceptance report](docs/FINAL_PRODUCTION_COMPLETION_20261130.md), and [academic evidence](evidence/README.md).

The demo has verified automatic Quest sign-in, same-network physical streaming, and a grounded spoken reply. Repeated tape calibration, controlled bilingual interruptions, and cross-network video remain open. Voice depends on a current verified Free-tier receipt and provider availability. Use a trusted HTTPS origin for browser media on other devices. Measurements are approximate and the system cannot assess navigation safety. [Privacy and cost](docs/COST_AND_PRIVACY.md)
