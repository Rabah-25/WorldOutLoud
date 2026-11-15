# Real disposable Supabase verification

On 2026-11-15 the user explicitly authorized a separate disposable Free project.
The signed-in dashboard showed Free Plan, enabled spend cap, no payment methods
and no invoices. Only one original project existed; a second Free project was
created with no paid add-ons. It is named `worldoutloud-disposable-tests`.
The original production link and production records were preserved. Its existing
additive migrations were not reapplied. Three legacy local Q&A remain preserved.

The two versioned migrations were applied only to the separate disposable project
in an isolated CLI workdir. Two synthetic example.com users were admin-confirmed
without sending email. Tests use real user JWTs for data operations; the new secret
key travels through `apikey` for authorized cleanup/admin work. It is never used
as a bearer JWT. All private credentials remain in ignored `.env.disposable`.

To reproduce in an independently authorized disposable Free project:

1. Verify Free quota in the normal signed-in dashboard before creating anything.
2. Apply the migrations using an isolated workdir and explicit `--remote=<ref>`.
   Supabase CLI v3.1 defaults can otherwise select the local database. Do not
   switch the root production link or use a production project for these tests.
3. Copy `.env.disposable.example` to `.env.disposable`, configure two confirmed
   synthetic users and the disposable project's credentials. Set the authorization
   flag only after approval. No real user captures are needed.
4. Run the following with the configured local models:

```powershell
.venv\Scripts\python.exe -m scripts.run_disposable_checks
.venv\Scripts\python.exe -m scripts.run_disposable_checks --pipeline
```

The runner rejects an unapproved target or a URL matching production. Live tests
additionally compare the test ref with the preserved root link. It refreshes user
tokens through normal Auth login, forces scheduled cleanup off and disables Gemini
generation. Real deletion tests deliberately delete only their synthetic fixtures.
Never point these opt-ins at production.

The three cloud tests passed: normalized 384D authenticated vector writes; French
semantic retrieval of English evidence; hybrid keyword ranking; time/label filters;
legacy unembedded search; duplicate reuse; direct cross-user table, vector update,
delete and private Storage denial; anonymous denial; malformed-vector rejection;
expiry/deletion visibility; actual Storage-byte and metadata retention cleanup.
Results are in root `evidence/test-results/disposable-semantic-cloud.json` and
`evidence/logs/disposable-cloud-tests-final.txt`. Mock tests remain separately labeled.

`scripts/check_expired_jwt.py` reproduces a provider-signed expired-token trial.
It temporarily changes ONLY the disposable project's Auth JWT expiry, waits for
propagation, obtains a real 60-second token, checks before/after, and restores the
prior TTL in `finally`. This changes persistent test settings: use only the
authorized disposable target. Recorded result: HTTP 200 before expiry, 403 after.

The pipeline uses real encoded synthetic video, real local models, real private
Storage/vector search and persisted Q&A. It is not physical-camera evidence.
The test project remains available for reproduction and occupies the second Free
slot. Keep the production retention worker disabled during diagnostics. Production
semantic backfill, human quality studies, quota exhaustion and device tests were
not executed. Free quotas can change: stop rather than upgrade or spend.
