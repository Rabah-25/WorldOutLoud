# Zero-additional-cost constraints and current limits

Supabase's official pricing page was checked on 2026-11-14:
https://supabase.com/pricing . Free lists $0/month, 500 MB database, 1 GB file
storage, 5 GB egress plus 5 GB cached egress, and 50,000 monthly active users.
It lists two active projects and pausing after one week of inactivity. Limits may
change; verify the actual authorized project's plan/quota before enabling the demo.

No project upgrade, billing activation, paid scheduled service, TURN relay, hosting,
Unity license purchase or model subscription was performed or is required by this code.
If an account/project is already paid or shares usage with other apps, this code cannot
make that account free. Use a dedicated Free project and let quota failures surface.

## Deliberate application bounds

- Upload selected frames only; max image dimension 640 in the server processor,
  JPEG quality reduction as needed and a 150,000-byte bucket/database limit.
- Novelty/sharpness/interval gating plus per-user content-hash deduplication.
- At most 200 pending/ready/deleting observations per user and 1,000 for the project.
  This bounds application-referenced image bytes to about 150 MB before cleanup,
  excluding other project/bucket data and provider overhead.
- Default 24-hour image/Q&A expiry; 500 Q&A per user; bounded search/image evidence.
- Existing computer runs cleanup once a minute; leases/retries live in PostgreSQL.
  No paid cron service or additional persistent local queue.
- In-flight processing, peers, user states and authentication caches are bounded.
  Rate/quota/connection failures are explicit; no provider or storage fallback.

These bounds reduce usage, but do not guarantee a monthly egress total: repeated
private-image reads, Auth requests, other clients and external project use still
consume resources. Monitor Supabase usage during measured demos. Do not upgrade
when limits are reached; stop capture or allow cleanup/recovery.

RLS, private Storage and actual retention passed in the separately authorized
disposable Free project; production cleanup remains disabled during diagnostics.
Physical retention is only complete when both the file and metadata deletion are
confirmed. Worker downtime or a paused project delays that process. See
supabase/README.md and docs/PRIVACY.md for the actual lifecycle and limitations.
