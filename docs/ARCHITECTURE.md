# Application targets

Meta Quest 3S is the **only native application**. Android phones and desktop browsers use the existing React dashboard; PWA installation is optional. No phone APK, CameraX, Kotlin or phone Gradle build is required. The Windows laptop runs FastAPI, vision, speech and WebRTC; Mobile Hotspot is configured by the owner separately. Shared Android SDK/NDK/JDK/ADB remain installed exclusively as required by Unity/Quest. Browser phone-camera acceptance under the professor's original assignment remains to be confirmed, without introducing another native app.

# Supabase-only architecture

```mermaid
flowchart LR
  Q[Quest 3S native Unity / PCA] -->|continuous WebRTC| R[Windows laptop FastAPI / aiortc]
  B[Android browser / optional PWA] -->|optional browser camera WebRTC| R
  L[Laptop React dashboard] -->|authenticated HTTPS| R
  B -->|authenticated HTTPS| R
  R -->|authorized redacted WebRTC| B
  A[Supabase Auth] -->|validated user JWT| R
  R --> V[Same-user authorized viewer]
  R --> F[Bounded OpenCV sharpness / novelty / enhancement]
  F --> O[EN-FR Tesseract / YOLO]
  O --> X[Local face redaction / fail closed]
  X --> I[PostgreSQL pending upload intent]
  I --> S[Private Supabase Storage JPEG]
  S --> D[Finalize metadata / objects in PostgreSQL]
  D --> H[Owner-scoped FTS / label / time search]
  H --> G[Gemini 3.5 Flash-Lite vision]
  R <-->|authenticated microphone / generated audio| GL[Gemini 3.1 Flash Live Preview]
  GL -->|owner-scoped memory / selected current-context tools| R
  G --> T[EN-FR text answers]
  GL --> AU[EN-FR generated voice]
  G --> P[Supabase Q-and-A + evidence references]
  D --> J[PostgreSQL cleanup jobs / leases]
  J --> C[Storage API delete then metadata finalize]
```

PostgreSQL is the single source of truth. There is no persistent local image directory,
question store, database, offline fallback, dual-write architecture or archive sync.
Video/JPEG/audio processing, token validation caches and current detections are bounded
RAM state. Model files are pretrained assets, not a separate observation memory.

## Identity and authorization

Browser and Quest use /api/auth/login and /api/auth/refresh against Supabase Auth.
The backend validates bearer tokens with the project's Auth /user endpoint; it never
trusts a caller-supplied user ID or unverified decoded JWT as identity. Successful
validations are cached for at most five seconds, bounded to 128 entries. Supabase
PostgREST/Storage independently validate the caller JWT and enforce RLS on each request.
The shared-secret identity mechanism has been removed.

Streams, publisher slots, frame gates, native estimates, Live occupancy and resumption
handles are scoped by validated user ID. A viewer must sign in as the stream owner;
there is no cross-user sharing policy. Active peers revalidate authorization every
30 seconds and close on failure. Supabase logout revokes refresh sessions; existing
JWT access-token expiry semantics still apply. Do not claim instantaneous global JWT
revocation. Prefer short access-token lifetimes appropriate to the demo.

Normal repository operations always use the caller JWT and publishable project key.
The secret API key is exclusively a server cleanup credential. RPCs revoke default
PUBLIC execution; user RPCs enforce auth.uid(), and cleanup RPCs grant only service_role.
Private bucket paths are owner UUID/observation UUID.jpg and are never accepted from
an image-request caller. Browser image blobs are transient and revoked on unmount.

## Data model

profiles references auth.users; devices and camera_sessions belong to profiles.
observations links session/owner and records image path, capture/receipt timestamp,
hash, bytes, expiry, OCR, processing metadata and state. detected_objects stores labels,
confidence, image-space boxes and valid optional ranges. Native Quest context is
stored in selected-frame processing metadata with its own timestamp and an explicit
concurrent_not_frame_aligned association; it is not falsely assigned to an exact RTP frame.
questions and answer_evidence keep the answer's supporting observations. Deleting an
image nulls its live evidence reference; Q&A itself expires separately after 24 hours.

## Upload/failure protocol

1. Reserve a pending observation in PostgreSQL under a project quota lock. Per-user
   session-scoped content hash uniqueness suppresses duplicate processing/uploads.
2. Upload only the chosen JPEG to the private bucket, without overwrite permission.
3. Finalize OCR/objects/processing metadata and ready state in one database transaction.

If any network step fails or its response is lost, no saved counter is incremented.
The API reports save_confirmed=false, which does **not** assert that an ambiguous
remote operation definitely rolled back. A durable pending intent lets cleanup find
uploaded bytes after a crash. No local retry database or local image copy is created.
One active processing job per user and one shared inference execution are bounded;
cloud failures back off that user's persistence attempts for 30 seconds.

## Retention/deletion

RLS exposes only ready, nonexpired observations/images. A delete request transaction
marks deleting and inserts a unique durable job. New uploads require a fresh pending
intent; no authenticated image overwrite policy exists. A two-minute grace exceeds
the application's bounded upload timeout. The worker claims at most 50 leased jobs,
deletes Storage bytes using the API, then transactionally removes metadata/job state.
If deletion/finalization fails, retry state/backoff remains in PostgreSQL; lost worker
leases expire. Repeating a Storage delete is idempotent. Orphan Storage metadata older
than ten minutes is reconciled into the same job queue. Storage metadata is only read
with SQL; actual files are never deleted by SQL manipulation of storage.objects.

The free development computer runs the worker every 60 seconds. No paid scheduled
service is needed. Offline/paused project time delays physical deletion, and health
reports that condition. Actual byte and metadata cleanup passed in the authorized disposable project; production cleanup stays disabled.
See supabase/README.md for crash cases and the opt-in live tests.

## Search and reasoning

PostgreSQL generated tsvector + GIN index uses the simple dictionary across EN/FR OCR,
object labels and related observation info. Search also filters ISO timestamps and
explicit labels. It is full-text keyword retrieval, with accent/inflection limitations,
not semantic similarity by itself. Normalized multilingual MiniLM embeddings and
Supabase pgvector now provide optional semantic/hybrid retrieval through owner-scoped
RPCs; actual cross-language SQL retrieval and two-user isolation passed in the
disposable project. Broad retrieval-quality evaluation remains pending.
Gemini and Live retrieve private evidence through the same user's repository. Q&A is
stored only in Supabase. Missing cloud memory causes a visible failure, not a local answer-history fallback.

## Integration update 2026-11-15

The selector now uses five-second pacing and bounded recent patch similarity.
Source orientation is explicit offer metadata; preview CSS mirroring does not affect
stored analysis. YOLOv9t ONNX can run directly in OpenCV DNN with the official labels.
OCR supports tesserocr with local eng/fra data as well as the existing Tesseract CLI.

Optional normalized multilingual ONNX embeddings feed only Supabase pgvector through
owner-authenticated RPCs. The migration is additive and existing rows remain searchable
without vectors. Vector errors preserve keyword search; image confirmation is separate
from optional embedding confirmation. See FINAL_INTEGRATION.md for actual local
inference results and the production migration verification. Default semantic mode stays off for new installs; the validated local configuration enables it.

Current scene reasoning uses the latest bounded RAM frame only while fresh and
streaming, independently of the archive selector. Historical evidence and Q&A live
only in Supabase. Gemini is the primary visual and conversational provider, gated by verified no-billing account eligibility. The independent local speech fallback sends bounded PCM16 to Vosk and returns Piper PCM only when explicitly selected.

Primary voice is Gemini Live, gated by verified account-specific Free eligibility and normal microphone consent. Original local speech remains opt-in fallback only. Selected images are redacted and requested on demand, never continuously uploaded to Gemini. See [restoration and quota controls](GEMINI_ARCHITECTURE_RESTORATION.md).
