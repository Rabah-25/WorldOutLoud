# Final integration effort: 2026-11-15

This is an incremental prototype with verified components and explicit remaining gates.
It is not a certified navigation aid. Existing Supabase data and the three retired
legacy Q&A records are preserved; no destructive integration test was run.

## Implemented changes

- Replaced global flips with explicit source mirroring/clockwise rotation metadata.
  Front-camera preview mirroring is independent. Regression tests verify asymmetric
  source pixels for 0/90/180/270 degrees with and without mirroring.
- Selection uses original-image sharpness, Gaussian-smoothed lighting-normalized
  similarity, strongest changed patch, bounded eight-scene history and a five-second
  minimum interval. Local scene changes can survive duplicate filtering. This is
  pixel-perceptual similarity, not a claim of learned visual semantics or perfect blur
  classification. It cannot distinguish every directional motion blur from defocus.
- OpenCV-DNN runs the pinned official YOLOv9t ONNX on CPU, with RGB/normalized
  letterboxing, source-space box conversion, confidence threshold and class-aware
  NMS. Matching 80-class labels are required. No door/stair/activity model was added.
- Tesseract can run in-process through the free tesserocr Windows wheel and eng/fra
  data, or via the existing CLI. Bounded grayscale resizing, median denoising and
  conditional CLAHE improve input. Missing tools never create fabricated OCR.
- Added an optional offline quantized multilingual MiniLM encoder, normalized 384D
  embeddings, owner-scoped vector write/search RPCs and an additive pgvector migration.
  Metadata filtering and keyword fallback remain. Embeddings live only in Supabase.
  Existing observations are not silently rewritten or backfilled.
  Real local EN-to-FR retrieval achieved 4/4 top-1 on a tiny authored translation set;
  three queries had no shared words with their expected English document.
- Regular Gemini requires the free-tier flag and falls back to labeled evidence on
  connection, quota or response failure. Responses include supporting timestamps.
- PWA manifest/icons, camera selection, source correction controls, privacy information,
  EN/FR browser dictation-to-question-to-TTS, consent, conversational states and object
  confidence/box display. Browser audio may be externally processed by its vendor.
- Session-refresh and late camera-start races are guarded. Revoking camera consent
  stops capture; optional recognition consent can be revoked independently.
- CLEANUP_ENABLED=false blocks scheduled/CLI credential acquisition for read-only
  diagnostics, even if the ignored .env has a valid secret key. Normal default true
  preserves the existing retention design. Destructive tests still require a dedicated
  explicitly authorized disposable project.

## Run on Windows

Use the existing configured .env; do not overwrite it with .env.example.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-ocr.txt
.venv\Scripts\python.exe -m scripts.fetch_local_assets
# If the pinned Meta assets have not yet been fetched:
powershell -ExecutionPolicy Bypass -File quest/bootstrap.ps1
```

Set these non-secret asset paths in the ignored .env:

```dotenv
YOLO_MODEL=quest/WorldOutLoud/Assets/OfficialMeta/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model/yolov9onnx.onnx
YOLO_LABELS=quest/WorldOutLoud/Assets/OfficialMeta/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model/SentisYoloClasses.txt
TESSDATA_DIR=models/tessdata
```

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
# In a second terminal:
npm.cmd run dev
```

Open http://localhost:5173. Sign in using your existing Supabase user; credentials
are entered only in the application. Confirm consent, select camera, start, wait
for a sharp new scene, then refresh the timeline. Read a sign, switch language,
ask a typed/spoken question and inspect the supporting history. Existing user data
must not be deleted just for a demonstration. Use docs/MOBILE.md for USB phone use.
For read-only diagnostics set CLEANUP_ENABLED=false in that process before startup.
Do not mistake a configured key/model for proof of successful real execution.

## Optional semantic activation

Install requirements-semantic.txt and run `python -m scripts.fetch_local_assets --semantic`.
The download is about 118 MB plus tokenizer assets; it has no account or paid API.
The model revision is e8f8c211226b894fcb81acc59f3b34ba3efd5f42 and its hash is checked
before inference. The user approved applying 202611150001_semantic_memory.sql to the linked project;
it is now applied. Do not rerun the initial migration against existing data.
Then set ENABLE_SEMANTIC_SEARCH=true and EMBEDDING_MODEL_DIR=models/multilingual-minilm.
Local embedding quality and actual vector RPC/RLS execution must each be evaluated;
passing a mock or SQL parser is not evidence of semantic retrieval quality.
Existing rows without embeddings remain keyword searchable. An explicit bounded
owner-token backfill is available as `python -m scripts.backfill_embeddings --limit 20`
using SUPABASE_BACKFILL_USER_TOKEN in the process environment. It does not use the
secret key, download images or delete records. Do not put a token in Git or chat. Optional vector write
failure does not undo or falsely unconfirm an already saved image.

## Real evidence and limits

- User-reported baseline: Supabase login/query/upload/display and a laptop stream
  receiving roughly 1,197 frames with 14 observations. These are user-reported
  observations, not measurements collected anew by this run.
- This run: three existing ready rows each had a matching readable private image.
  Actual local YOLOv9t inference on those camera images took 94.55, 108.83 and
  142.18 ms and returned person detections. These outputs are not hand-labeled
  accuracy scores or person identification. No existing images were rewritten.
- Actual Tesseract inference exactly read four rendered EN/FR cards. First-call
  time was 446.75 ms; subsequent calls were about 58-60 ms. This small controlled
  set does not establish physical-sign or document accuracy.
- Actual multilingual ONNX retrieval: 4/4 top-1 on four English documents/French
  queries, roughly 2.7-4.7 ms per query after a 1.08 s cold model load. This verifies
  meaning-based local retrieval, not real Supabase vector execution or field quality.
- Actual mobile-emulated browser: 390px viewport/390px scroll width in EN and FR,
  no horizontal overflow, standalone manifest, unmirrored default preview, disabled
  camera before sign-in. Browser audio APIs exist; spoken execution was not tested.
- The screenshot tool rejected the workspace destination and its inline capture
  did not complete. No new screenshot was fabricated or claimed.
- The first temporary verification-server launch restored the regular cleanup
  credential through dotenv despite an empty Windows override. It was stopped and
  replaced with an explicit worker-disabled process. No destructive cleanup test was
  run; no assertion that this brief normal worker activity deleted nothing is made.
- Secret-key reads bypass RLS, so they do not verify two-user isolation. No fresh
  real Auth/RLS/retention test is claimed without two test JWTs/disposable project.
- Unity/ADB are unavailable. Native source/core/model checks are separate from Unity
  API compilation, APK creation and actual Quest passthrough/depth/audio execution.
- Gemini keys exist, but no Gemini or Live model is configured/verified. No paid or
  unverified model was enabled or called. Vosk/Piper models are also unavailable.

## Completion matrix

| University capability | Status | Evidence / gate |
|---|---|---|
| Phone/browser continuous WebRTC | PARTIAL | Real synthetic media test; laptop operation user-reported; physical Android pending |
| Sharp/new/informative selection | VERIFIED | Local regression and synthetic selection experiment; field tuning remains |
| Local pretrained object detection | VERIFIED | Actual YOLO on three existing camera images; no accuracy dataset |
| English/French OCR | VERIFIED | Actual engine on four rendered cards; physical-sign evaluation pending |
| Supabase metadata/private images | VERIFIED | Three actual matching reads; writes user-reported plus contract tests |
| Auth/refresh/user isolation | PARTIAL | Automated contracts; real sign-in user-reported; two-user direct RLS test pending |
| Retention and deletion | IMPLEMENTED BUT UNVERIFIED | Durable worker/retry tests; dangerous cloud test intentionally skipped |
| Time/text/object retrieval | PARTIAL | Existing RPC and contracts; field relevance dataset pending |
| Meaning-based retrieval | IMPLEMENTED BUT UNVERIFIED | Local model/vector path and additive SQL; owner-token vector writes and isolation pending |
| Evidence Q&A/history | PARTIAL | Contract tests and honest evidence fallback; real reasoning model unconfigured |
| Spoken EN/FR interface | PARTIAL | Browser integration/API availability; microphone/TTS field trials pending |
| Installable accessible mobile app | PARTIAL | Manifest/build/390px EN-FR rendering; physical PWA acceptance and APK pending |
| Web dashboard | PARTIAL | Build, Auth tests, responsive browser; authenticated interaction field rerun pending |
| Quest camera/YOLO/depth/WebRTC/audio | BLOCKED | Native source exists; Unity/editor/APK/device unavailable |
| Safety/privacy | PARTIAL | Consent/uncertainty/no-face-ID protections; broader adversarial/user evaluation pending |
| Presentation/team/defense | VERIFIED | Written material; student oral understanding and participant feedback still pending |
| Participant feedback | NOT IMPLEMENTED | Consent-aware protocol exists; no feedback fabricated |

## Reproduce verification

```powershell
.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider
npm.cmd test
npm.cmd run build
.venv\Scripts\python.exe -m compileall -q backend scripts
.venv\Scripts\python.exe -m scripts.collect_evidence
.venv\Scripts\python.exe -m scripts.evaluate_ocr
.venv\Scripts\python.exe -m scripts.evaluate_semantics
.venv\Scripts\python.exe -m scripts.check_secrets
```

The cloud read experiment is `python -m scripts.verify_existing_cloud`: bounded to
three rows/images, read-only secret-key access, no cleanup or upload. Run only against
your authorized project. Do not run retention integration on the current data project.

## Measurement coverage

| Measurement | Actual evidence |
|---|---|
| Camera FPS and WebRTC transport latency | No new physical measurement; synthetic encoded-media transport tested |
| Selector latency | Actual synthetic median/p95 in evidence/performance/synthetic-selection.json |
| YOLO inference | Three actual existing camera images, 94.55-142.18 ms |
| OCR inference | Four rendered cards, 57.83-446.75 ms including first initialization |
| Embedding query inference | Four authored FR queries, 2.74-4.73 ms; load1084.63 ms |
| DB query and image retrieval | One query1537.61 ms; three private reads2775.14-3547.45 ms in this network run |
| DB save time | Instrumented save_ms; no new authenticated upload timing collected |
| Full question-to-answer/speech latency | Not measured against a real model/microphone |
| CPU/GPU utilization and peak RAM | Not measured; core processing and history are bounded by design |
| Supabase total storage usage | Not measured; three read samples must not be treated as bucket totals |

No confidence interval, detection accuracy or broad retrieval/answer accuracy is
claimed from these tiny checks. The production vector dry run succeeded. Automatic approval review initially rejected
application; the user then explicitly approved it, and it applied successfully. Both
migration versions match local history. Vector columns and RPCs are visible; real
search execution with no user context returns no rows, and anonymous execution is
rejected (401). Owner-token writes and two-user isolation remain NOT-RUN.

Final local suite: 43 Python tests passed, 2 opt-in cloud tests skipped, 6 JavaScript tests passed, frontend build PASS, 11 compiled native core checks PASS, C# syntax PASS, Python compilation PASS, model/SQL grammar checks PASS and private credential scan PASS.


## Approved migration follow-up

The user explicitly approved the production additive migration. Supabase CLI applied
202611150001 successfully and migration list shows both versions synchronized.
Read-only checks verified embedding/embedding_model columns, both RPC definitions,
actual vector-search execution returning no rows without a user identity, and an
anonymous RPC rejection (HTTP401). This is stronger than grammar-only evidence but
still does not prove owner-token vector writes or two-user RLS isolation.
No observation backfill, user changes, image writes or cleanup tests were performed.
Semantic mode remains disabled until those remaining user-token checks are completed.
Evidence: evidence/test-results/production-vector-migration.json. The earlier dry-run
report remains as historical evidence rather than being rewritten as an application.
