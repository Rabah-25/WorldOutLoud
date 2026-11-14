# WorldOutLoud

**See through AI. Understand through sound.**

University project: Multimedia Database and Image Processing, Fall 2026/2027.
English and French only. Two students. $0 additional spending.

## What runs

React dashboard/mobile browser camera → actual WebRTC video → Python aiortc server
→ bounded OpenCV frame selection → optional Tesseract/YOLO → private SQLite image
memory → text/time or optional multilingual semantic retrieval → short evidence-based
answer → browser speech. Authorized viewers receive the server's relayed video track.
No prerecorded video, simulated detection or invented depth is used.

The native Quest Unity project and camera/YOLO/depth/WebRTC/voice source now live in
`quest/WorldOutLoud`, with a pinned official-sample bootstrap and scene/APK generator.
**Unity compilation, APK and device tests remain BLOCKED/NOT-RUN**. Gemini Live has
a proxy/native client and simulated protocol tests; real provider access is untested.
See [component report](evidence/COMPONENT_REPORT.md), [test matrix](evidence/TEST_MATRIX.csv)
and [Quest build instructions](quest/README.md).

See [Quest status](quest/README.md)
and [verification](docs/VERIFICATION.md). A phone browser client is implemented;
an independently packaged Android app remains outstanding unless the professor
accepts the browser workflow or Quest replacement in writing.

## Local setup (Windows)

Install Node.js 22+ and Python 3.12. No cloud account is required for local memory.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
Copy-Item .env.example .env
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

Put that random value in `.env` as APP_TOKEN. Keep it secret. Start two terminals:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
npm.cmd run dev
```

Open http://localhost:5173, enter the secret, connect, confirm consent, start camera.
Open another tab, enter the same secret, confirm consent, choose Watch live.
Refresh status/timeline after capture. Ask a typed question or dictate, then press Ask.
Only one publisher and at most six peers are supported. All secret holders share
one demonstration workspace; this is **not** a multi-user hosted service.

For an Android phone, use Chrome over a trusted HTTPS origin. HTTP over a LAN IP
cannot normally access getUserMedia. For USB development, `adb reverse tcp:5173
tcp:5173` and `adb reverse tcp:8000 tcp:8000` allow phone localhost access; install
Android platform tools separately. Two remote devices need reachable ICE candidates
on the same LAN and HTTPS. No paid TURN server is configured; cross-NAT streaming
is not guaranteed. For LAN use bind both services to the LAN address and configure
the firewall deliberately. Do not expose the demo on the public internet.

## Vision and memory configuration

- Install Tesseract with **eng and fra** language data and add it to PATH. Missing
  OCR is visible in status. OCR errors are reported instead of silently fabricated.
- Install `requirements-vision.txt` for Ultralytics and semantic retrieval. Download
  a licensed pretrained YOLO model explicitly, set YOLO_MODEL to its local path.
  This runs on the development computer; Quest local inference is separate.
- Set EMBEDDING_MODEL to a downloaded multilingual SentenceTransformer model path
  (e.g. paraphrase-multilingual-MiniLM-L12-v2). Default retrieval is lexical, not
  semantic. Semantic quality and thresholds need bilingual evaluation.
- Optional Gemini: set GEMINI_API_KEY, a currently free-tier eligible GEMINI_MODEL,
  and ALLOW_CLOUD_IMAGES=true only after consent. Images then leave your computer.
  No automatic retries or paid fallback. Free-tier eligibility/quotas are account
  dependent; never attach billing for this project. Browser speech services may
  also transmit audio to their vendor. Typed questions and local evidence remain
  usable when speech/Gemini is unavailable.
- Optional Supabase: run `supabase/schema.sql` in your own free-tier project,
  set the server-only credentials, then run `python -m backend.archive`. This is a
  manual archive of up to 500 recent observations, not live replication. It does
  not archive question history. Cloud deletion/retention is not automated yet;
  do not archive personal data until that outstanding work is complete.
- Local retention deletes images, observations and question records older than
  RETENTION_DAYS (default 7) at startup and hourly. Deletion of a local observation
  does not delete a separately archived cloud copy.

## Checks

```powershell
.venv\Scripts\python.exe -m pytest -q
npm.cmd test
npm.cmd run build
```

Use [demo instructions](docs/DEMO.md) and record actual device measurements in
[evaluation](docs/EVALUATION.md). Passing synthetic tests does not establish
real-world accuracy or accessibility with visually impaired participants.

## Safety, academic integrity and ownership

No face recognition. Test only with consenting people. Do not rely on this for
navigation, traffic, obstacle avoidance or route safety. Distances remain unknown
unless aligned spatial measurements are actually available. Read
[privacy](docs/PRIVACY.md), [architecture](docs/ARCHITECTURE.md),
[requirements](docs/REQUIREMENTS.md) and [team responsibilities](docs/TEAM.md).

Initial implementation is AI-assisted. Student contributions and experiments must
be recorded honestly; neither student should claim these generated files as
independently authored work without review and explanation.
