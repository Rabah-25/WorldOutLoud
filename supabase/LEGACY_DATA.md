# Preserved legacy Q&A disposition

The retired ignored `data/memory.sqlite` artifact contained zero observations/images
and three question/answer records when inspected read-only. The user explicitly
answered **Preserve until Supabase migration**. It remains untouched and is not an
application database: no runtime module opens, reads, writes, falls back to or syncs it.
The obsolete backend process was stopped. No replacement local database or backup copy
was created, and none of its contents were committed or uploaded.

One-time migration is blocked until an authorized Supabase project and intended owning
Auth account are specified. Confirm which account owns the old records, import the
original language/question/answer/timestamps through a reviewed one-time migration,
and verify all three in Supabase before removing the old artifact. Historical evidence
IDs with no retained images must remain unavailable, never fabricated.

No legacy importer is included in application code. This preservation exception is
the user's explicit data-disposition instruction, not a supported second memory store.
