# Verification: Supabase architecture correction

The previous local-database and manual-archive paths are removed from application
source. Current evidence is under root evidence/. Historical test logs in Git history
do not establish the current storage architecture.

## Executed locally

- Supabase Auth/REST/Storage **contract mocks** cover validated login/token rejection,
  isolation, selected upload, object/OCR metadata, FTS/time/label payloads, history,
  private retrieval, deletion and retry/retention orchestration.
- Tests cover duplicate suppression, rate/quota/connection errors, ambiguous upload
  response loss, metadata-finalization failure, deletion-finalization failure,
  idempotent retry and orphan reconciliation.
- Real encoded synthetic WebRTC reaches server and same-user receiving peer while
  persistence is mocked; a different user's viewer is rejected.
- Browser login/refresh/sign-out and stale login-response isolation tests pass.
- PostgreSQL grammar parsing validates the versioned SQL/PLpgSQL migration. This
  does not execute schema grants, functions, triggers or RLS on Supabase.
- Native core checks compile; authored native source passes syntax checks. Unity
  package/API compilation and APK/device execution remain NOT-RUN.
- Actual counts/output, build logs and synthetic timings are recorded by
  `python -m scripts.collect_evidence` under evidence/logs and evidence/test-results.

## Real cloud: partial (updated 2026-11-15)

Authorized project keys are now configured. Three actual ready records and matching
private Storage images were read using the secret apikey (see real-cloud-read-inference.json).
This does not establish user JWT validation or two-user RLS. No fresh real Auth,
retention, quota or deletion result is claimed. The genuine
integration tests are explicitly skipped unless their environment opt-ins and
disposable project credentials are supplied. Provider mocks are not genuine RLS proof.

Before accepting this architecture as operational: apply migrations to the authorized
Free project, test both direct PostgREST and direct Storage isolation with two users,
observe actual private uploads/search/history, run deletion and expiry through the
grace/lease loop, confirm both bytes and metadata disappear, and test failure recovery.
Use supabase/README.md and tests/test_supabase_live.py. Do not supply secret API keys
to clients or activate billing to run these tests.

## Preserved legacy data

The retired ignored file contains zero images/observations and three Q&A records.
The user explicitly requested preservation until Supabase migration. It is not used,
opened, synchronized, backed up into a new database or exposed by the application.
Migration needs a real Supabase target and an explicitly selected owning Auth account.

## Other outstanding gates

Unity/Android toolchain and physical Quest; real Gemini Live model/account access;
real local speech/OCR model validation; real EN/FR search/answer quality and feedback;
and professor approval of the Android/Quest deliverable decision. No successful
hardware run, real provider handshake or participant feedback is fabricated.

## New local actual inference

YOLOv9t/OpenCV ran on three existing camera images. Tesseract eng+fra recognized
four rendered cards. Quantized multilingual MiniLM ranked four French queries against
English descriptions with 4/4 top-1, including three without lexical overlap. These
are deliberately small tests; they are not field accuracy or cloud-vector validation.
See FINAL_INTEGRATION.md and the dated machine-readable evidence under evidence/.
