# WorldOutLoud

**See through AI. Understand through sound.** EN/FR university visual assistant.

**Pre-test handoff:** [READY FOR PHYSICAL QUEST TESTING](docs/FINAL_PRETEST_READINESS.md). Run `.\scripts\preflight-worldoutloud.ps1`, then `.\scripts\start-worldoutloud.ps1` from this root. The latter automatically starts the verified local model, backend/dashboard and trusted HTTPS; Ctrl+C stops owned resources. No headset installation or settings changes are automated.

[Final requirements matrix](docs/FINAL_REQUIREMENTS_MATRIX.md), [final release and verification report](docs/FINAL_RELEASE_REPORT.md) and [remaining hardware gates](docs/REMAINING_HARDWARE_ACCEPTANCE.md) (22 November 2026).

Current integration: [real generative vision, conversation, transport and build results](docs/FINAL_FUNCTIONAL_COMPLETION.md). Local model setup and test commands are in [GENERATIVE_VISION_AI.md](docs/GENERATIVE_VISION_AI.md); use `-LocalVision` on the existing demo launcher after verified assets are present. Gemini Live and physical acceptance remain separate gates.

From this permanent folder, run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify-project.ps1`. The separate `scripts/run-end-to-end-demo.ps1` exercises real encoded synthetic video, models, disposable Supabase and Chrome; it is not physical camera verification. The Quest is the only native application target. Android phones use this same responsive dashboard directly in Chrome or another supported browser; no phone APK or installation is required. Optional PWA installation is a convenience. See [mobile browser use and verification](docs/MOBILE.md).

The redesigned dashboard has a [design guide](docs/UI_UX_DESIGN.md), [deployment procedure](docs/PRODUCTION_DEPLOYMENT.md), and [verification report with release status](docs/PRODUCTION_VERIFICATION.md).

**Supabase is the only persistent application data platform:** PostgreSQL metadata,
Supabase Auth identities and a private Storage image bucket. No local database,
offline image memory, sync database or storage fallback is implemented.

Camera â†’ actual WebRTC â†’ FastAPI/OpenCV â†’ useful-frame selection â†’ OCR/YOLO â†’
Supabase Storage + PostgreSQL. Questions â†’ owner-scoped Supabase full-text/time/label
search â†’ evidence/images â†’ Gemini/local-VLM/evidence response â†’ spoken output; Q&A is saved
in Supabase with supporting observation references. Keyword search is complemented by optional normalized multilingual embeddings and Supabase pgvector; both paths have real disposable-project tests.

Final candidate: Unity6000.3.0f1 compilation and ARM64 IL2CPP build passed on21 November2026; the separate Release APK is signature/package/hash verified and not installed. Current HTTPS/software media tests passed; final hardware acceptance remains pending. See [release details and exact local APK path](docs/FINAL_RELEASE_REPORT.md).

The native Unity Quest project is in [quest/WorldOutLoud](quest/WorldOutLoud), with
[exact build instructions](quest/README.md). Native camera, YOLOv9t, approximate
depth, continuous WebRTC, microphone/speakers and Live source are present.
**Unity compilation, APK creation, physical Quest installation/update and idle
startup passed on 2026-11-16. Physical camera capture and GPU inference execution
passed on 2026-11-17; object labels, depth, audio, Quest streaming and Gemini Live
remain unverified.** See the [camera repair report](docs/QUEST_CAMERA_REPAIR_20261117.md), [build report](docs/QUEST_BUILD_20261116.md)
and [actual device/HTTPS test report](docs/QUEST_DEVICE_20261116.md).
Headset work follows the [stock-device boundary](quest/STOCK_DEVICE_POLICY.md):
only the verified WorldOutLoud app may be installed/updated; no OS, firmware,
system applications or headset settings may be changed.
The working browser workflow remains for the original phone requirement, pending
explicit professor approval of any replacement.

## Configure Supabase first

Use an authorized **Free** project and apply [the migration/setup instructions](supabase/README.md).
Create the two student Auth accounts in that project; no shared demo secret or fake
users are built into the application. Copy `.env.example` to `.env` and configure:

```dotenv
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_PUBLISHABLE_KEY=YOUR_PUBLIC_PROJECT_KEY
SUPABASE_SECRET_KEY=sb_secret_YOUR_SERVER_ONLY_WORKER_KEY
```

Never commit keys or paste a secret API key into browser/Quest config. The public
key is for server Auth requests; user data operations carry the validated user JWT.
The secret API key is used only by the bounded retention worker.

If configuration/network/quota is unavailable, the app reports the failure. It does
not store observations elsewhere or pretend they were saved. Production diagnostics remain read-only with cleanup disabled. Real two-user Auth, vector/RLS, private Storage and retention tests passed in a separately authorized disposable Free project; see [cloud testing](docs/CLOUD_TESTING.md).

## Run locally (development computer)

Install free Python 3.12 and Node.js 22+, then:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
Copy-Item .env.example .env
```

After configuring the project/migration/keys, run in separate terminals:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
npm.cmd run dev
```

Open http://localhost:5173 and sign in with your Supabase Auth email/password. Sign
in to the **same user account** on a camera publisher and its authorized viewer.
Other users cannot access that user's stream, images, metadata or history. Cross-user
sharing is not implemented. Confirm consent, start camera, watch live, refresh the
timeline and ask a question. Tokens are held in memory and refreshed; closing the
tab requires sign-in again. Expired stream authorization closes the peer; reconnect
using the refreshed session. Sign-out clears displayed private data and stops capture.

For a physical phone use trusted HTTPS or USB development with localhost port
forwarding. A plain HTTP LAN IP normally cannot access browser cameras. Quest uses
HTTPS/WSS with trusted certificates. No paid TURN/tunnel is configured; cross-NAT
connectivity is not promised.

## Optional vision and reasoning capabilities

- Tesseract plus **eng/fra** language data on PATH enables real local OCR. Input/output
  is piped in memory. Missing OCR is shown in status, never replaced by fake text.
- Install requirements-vision.txt and set YOLO_MODEL to licensed local pretrained
  server weights. Native Quest inference uses the separately pinned official model.
- Set GEMINI_API_KEY/GEMINI_MODEL and ALLOW_CLOUD_IMAGES=true only for a verified
  free-only project and consented images. No paid fallback or billing activation.
- Gemini Live also requires ALLOW_GEMINI_LIVE=true, FREE_TIER_CONFIRMED=true and an
  actually accessible GEMINI_LIVE_MODEL. No real Live handshake is claimed here.
- Local speech fallback requires requirements-speech.txt, Vosk EN/FR models and a
  Piper executable/voices. Generated audio remains in memory. Missing services fail clearly.
- Optional local multilingual ONNX embeddings and an additive Supabase pgvector migration are implemented. The configured development environment now enables semantic search after actual disposable-project validation. New installations should validate their model/migration first. See docs/FINAL_INTEGRATION.md.

## Retention and privacy

Only selected frames are uploaded, resized and JPEG-bounded to 150,000 bytes.
Observations/Q&A default to 24-hour retention. Caps are 200 observations per user,
1,000 per project and 500 Q&A per user. PostgreSQL deduplicates image hashes per user.
Deletion returns **202 deleting**: data is hidden by RLS immediately, then durable
jobs remove Storage bytes through the Storage API and finalize metadata deletion.
Retries/leases, stale upload cleanup and orphan reconciliation run every minute
while the development backend is running and CLEANUP_ENABLED=true. Current diagnostic configuration keeps it false. Physical cleanup pauses when that worker
or project is unavailable; expiry access policies do not themselves delete bytes.
See [cost/privacy](docs/COST_AND_PRIVACY.md) and [cleanup details](supabase/README.md).

Three pre-existing Q&A records in the retired, ignored local artifact are preserved
**at the user's explicit request pending Supabase migration**. The application never
opens it and has no import, fallback or sync path using it. See [legacy disposition](supabase/LEGACY_DATA.md).

## Verify and review

```powershell
.venv\Scripts\python.exe -m pytest tests -q
npm.cmd test
npm.cmd run build
dotnet run --project quest/CoreChecks
dotnet run --project quest/SourceChecks
```

Install requirements-test.txt and run `python -m scripts.collect_evidence` to record
sanitized logs, migration grammar validation and synthetic experiments. Cloud tests
are opt-in and skipped without authorized project/test-user credentials.

Review [verification](docs/VERIFICATION.md), [architecture](docs/ARCHITECTURE.md),
[requirements](docs/REQUIREMENTS.md), [evidence](evidence/README.md),
[demo](docs/DEMO.md) and [team responsibilities](docs/TEAM.md).

No face recognition. Test only with consent. Never use output as a navigation/safety
decision or replacement for a white cane/guide dog. Implementation is AI-assisted;
students must review, explain and record their real contributions. PR #1 stays draft.

## November integration update

See [final integration and verification](docs/FINAL_INTEGRATION.md) for the completion
matrix, exact local model configuration, phone browser use and measured evidence.
The [mobile guide](docs/MOBILE.md) reuses this frontend as a standalone PWA.
Run `python -m scripts.fetch_local_assets` after installing requirements-ocr.txt to
obtain the hash-checked free English/French Tesseract language data. The existing
Meta bootstrap provides the ONNX YOLOv9t and matching 80-class labels, so the server
can run them directly with OpenCV without installing PyTorch/Ultralytics.
