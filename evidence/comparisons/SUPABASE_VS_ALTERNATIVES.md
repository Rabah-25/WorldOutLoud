# Supabase decision for this project

This report records architecture reasoning and reproducible checks, not fabricated
provider speed/accuracy benchmarks. Supabase is the team's required persistent platform.

| Option | Advantages for WorldOutLoud | Disadvantages / reason not selected |
|---|---|---|
| Supabase Auth + PostgreSQL + private Storage | One identity system, relational session/observation/object/Q&A/evidence model, RLS, FTS, private images and future pgvector in the same platform | Network dependency; free quotas/pause; Storage/DB are not one atomic transaction; careful RLS/grants and retry jobs required |
| SQLite | Simple embedded SQL with low local setup burden | No managed Auth/private cloud object service or cross-device RLS; local persistent memory conflicts with the selected single-platform architecture. Removed from the application, not retained as fallback or development DB |
| Firebase | Integrated identity and object storage; established client SDKs | Different document/rules model for relational evidence and SQL search; would add migration/learning scope. No claim that it is inherently less secure or slower |
| Custom PostgreSQL deployment | Full SQL/control and freedom to implement auth/vector search | Team must operate Auth, TLS, object storage, access policies, deletion jobs, backups and deployment. Additional operational burden for two students and $0 additional spending |

## Reproducible comparisons and limits

1. `python -m scripts.check_supabase_migration` parses actual PostgreSQL and PL/pgSQL
   grammar without a local database. It does not prove RLS on a running project.
2. `pytest tests/test_supabase_repository.py` exercises successful and failed
   multi-step writes/deletes, owner isolation, duplicate image-upload suppression,
   private retrieval and retry/idempotency using a labeled provider contract mock.
   Mock timings are never presented as network/cloud performance.
3. The two opt-in tests in tests/test_supabase_live.py verify real direct table/Storage
   isolation and, separately, actual expired file + metadata cleanup in a disposable
   authorized project. Both passed in the explicitly authorized separate disposable Free project; default local runs still skip them.
4. Once authorized, record upload/search/private-read/delete p50/p95, transferred bytes,
   row/file counts before/after, retry convergence and quota failures on the same project
   and same consent-safe inputs. Measure cloud use from its real logs/dashboard.
5. The implemented vector-search path stores genuine EN/FR embedding vectors in
   Supabase PostgreSQL (e.g. pgvector), compare held-out recall@3/MRR against FTS and
   record model/latency/storage costs. Actual semantic SQL and two-user isolation passed; a broad held-out quality comparison is still pending.

No alternative provider account was created, no external benchmark was invented and
no prohibited local database was reintroduced for testing. Official references:
https://supabase.com/docs/guides/database/full-text-search ,
https://supabase.com/docs/guides/storage/security/access-control ,
https://supabase.com/docs/guides/storage/management/delete-objects ,
https://supabase.com/pricing .
