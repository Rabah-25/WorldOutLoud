# Supabase setup, migrations and lifecycle

Supabase is mandatory and is the only persistent application data platform. No local
database, development database, offline fallback or archive synchronization is supported.

## Prerequisites and migration

1. Choose an authorized **dedicated Free** Supabase project; do not enable paid billing.
2. Configure email/password Auth and create the student accounts through that project's
   authorized dashboard workflow. No automatic public signup/email sending is performed.
3. Use the Supabase CLI's remote migration workflow; a local database/Docker is not needed:

```powershell
supabase login
supabase link --project-ref YOUR_AUTHORIZED_PROJECT_REF
supabase db push
```

Supply CLI account/database credentials through its supported secret prompts/environment,
not Git. The initial `migrations/202611140001_supabase_only.sql` is already applied in the current linked project. Never rerun it to replace existing data.
It creates the schema/RLS/RPCs/private bucket and must be applied transactionally.
It deliberately rejects a nonempty existing observations bucket. Existing incompatible
cloud tables also fail rather than being dropped. Review/migrate any previous cloud
data explicitly; never delete it to make setup pass.

4. Put SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY and the server-only
   SUPABASE_SECRET_KEY in ignored `.env`. The first two enable Auth/user-scoped
   requests; the role key enables cleanup only. Never embed role keys in apps.
5. Start the Python backend. `/api/config` reports configuration; authenticated
   `/api/status` performs a real owner-scoped query and exposes cleanup errors.
   A configured URL/key is not proof of connectivity or successful cloud integration.

## Schema

- profiles → auth.users identity; devices → owner; camera_sessions → device/owner.
- observations → session/owner, pending/ready/deleting state, private path/hash/bytes,
  timestamps/expiry, OCR/info/sharpness/processing JSON and indexed search vector.
- detected_objects → owned observation, label/confidence/box/valid optional range.
- questions + answer_evidence → owned Q&A and supporting observation IDs.
- storage_cleanup_jobs → PostgreSQL durable retry leases for observations and orphans.

No caller may choose an arbitrary owner ID. RLS protects direct table/Storage reads;
mutating RPCs use auth.uid() and explicitly restricted grants. The bucket is private.
Auth-user deletion is restricted by profile references until owned data is explicitly
cleaned up; do not bypass that safeguard or delete Storage metadata with SQL.

## Upload states and failure recovery

Reserve pending metadata before the Storage upload. Upload a selected JPEG without
upsert. Finalize metadata/object rows and ready state transactionally. Duplicate
content hashes per user return an existing status without a second upload.

An ambiguous network failure may occur after a remote commit. The application reports
save_confirmed=false and does not increment its confirmed-save counter. It does not
assert that the provider definitely rolled back. Pending rows/known object paths remain
in Supabase for recovery; no local persistent buffer is created.

## Retention/deletion

Default image and Q&A expiry is 24 hours; access RLS hides expired/deleting content.
API delete returns 202 only after a durable deletion transaction, then the file is
inaccessible to normal readers. The worker waits two minutes, claims leased jobs,
deletes through the Storage API, and removes the observation/job in a DB transaction.
Evidence references become null safely; expired Q&A is separately removed. Camera
sessions older than seven days are removed only when no observation still references them.

Abandoned pending uploads older than ten minutes are queued too. Storage metadata
with no observation reference and age over ten minutes is reconciled into the same
queue, covering late/abandoned uploads. Only bucket='observations' is scanned; this
must be a dedicated application bucket. Leases last one minute; normal API deadlines
are 20 seconds. Failures back off in PostgreSQL. A crash after Storage deletion but
before DB finalization repeats the idempotent delete. A lost retry response is recovered
when the lease expires. Concurrent workers use SKIP LOCKED and lease tokens.

The backend runs a bounded worker every 60 seconds. You can also run one batch:
`python -m backend.cleanup`. Missing/wrong credentials or provider failures are visible
in health. While the computer/worker or Free project is offline/paused, physical
cleanup is delayed; RLS expiry is not a claim that Storage bytes were deleted.
Current cloud retention is **implemented but not verified against real Supabase**.

## Search

search_observations uses generated simple-dictionary tsvector/GIN and parameterized
websearch_to_tsquery, ISO timestamp bounds and explicit object labels. It searches
EN/FR OCR and observation information without claiming semantic similarity. Native
labels in info are explicitly concurrent context, not an exact image-frame association.
Optional embeddings/pgvector are implemented by the additive 202611150001 migration. Local EN/FR model retrieval has actual evidence; the production migration was explicitly approved and applied. Real owner-token vector writes, semantic SQL and two-user isolation now pass in the separate disposable project. The validated local configuration enables semantics; new installations must validate their own migration/model.

## Genuine cloud tests

Use a disposable authorized test project with this migration, two real Auth users and
their access tokens. Set RUN_SUPABASE_INTEGRATION=1 and SUPABASE_TEST_TOKEN_A/B,
then run `python -m pytest tests/test_supabase_live.py`. The test uploads a real synthetic
JPEG, verifies direct PostgREST/Storage isolation, search/history, and queues deletion.

For actual deletion/expiry proof additionally set RUN_SUPABASE_CLEANUP_INTEGRATION=1,
SUPABASE_TEST_PROJECT_REF and the worker key. This deliberately expires its test row,
waits through the grace interval and checks both metadata and private bytes disappear.
The cleanup worker may process other due jobs in that **disposable project**; do not
point it at unrelated production data. These tests passed against the explicitly authorized disposable Free project.
Default local runs skip them unless opted in; this does not convert mocks into proof. Regular unit tests use a clearly labeled in-memory contract mock.

## Legacy Q&A

See LEGACY_DATA.md. Three existing Q&A records are preserved unused per the user's
explicit instruction. No runtime import/fallback/sync path accesses them.

### Cleanup authentication

Use `SUPABASE_SECRET_KEY=sb_secret_...` on the server only. Both the scheduled
worker and standalone CLI send this opaque key exclusively in `apikey`; they do
not send it as an Authorization Bearer JWT. The legacy service-role environment
variable is not a fallback. SQL grants still use the PostgreSQL `service_role`
role, which the gateway assigns to secret-key requests.

Reference: [Supabase API key migration](https://supabase.com/docs/guides/getting-started/migrating-to-new-api-keys).

For a read-only diagnostic server use CLEANUP_ENABLED=false. This overrides configured
worker credentials; normal default true preserves retention. See docs/FINAL_INTEGRATION.md
for the production migration verification and current verification distinctions.

For guarded fresh-token execution and the additional semantic cloud test, use
`python -m scripts.run_disposable_checks`. See docs/CLOUD_TESTING.md for isolated
CLI workdirs, target guards and the real expired-JWT experiment. Never direct the
opt-in destructive tests at production.
