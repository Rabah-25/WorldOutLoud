> Current final verification (21 November 2026): [release report](FINAL_RELEASE_REPORT.md) and [complete requirements matrix](FINAL_REQUIREMENTS_MATRIX.md) supersede earlier snapshots below. Final hardware acceptance is pending; historical success does not verify the new APK.

# Privacy

Supabase is the only persistent application platform. Selected images, OCR/objects,
timestamps and Q&A are stored in an authorized Supabase project. Profiles refer to
Supabase Auth identities; each user owns devices/sessions/observations/history.
Only useful selected frames are uploaded. No face recognition is implemented.

Voice uses Gemini Live exclusively. Earlier engine-specific setup and results are superseded by the current removal audit.

Camera frames, selected image bytes during upload, audio and native current context
are transient bounded RAM buffers. They are not a separate persistent memory system.
Tests use explicitly labeled in-memory provider mocks and synthetic frames.

Images expire from authorized visibility after 24 hours. Physical deletion requires
the cleanup worker/project to be available; durable jobs retry both Storage and metadata
operations, reconcile abandoned uploads/orphans, and safely update evidence references.
Offline time delays physical deletion and must be reported, not described as completed cleanup.

Gemini selected-image upload requires separate explicit consent and free-account
configuration. Gemini Live is the sole speech recognition/generation provider. Native Live sends
consented microphone audio and optional selected images via the authenticated backend.
No raw audio archive is created. Review provider terms before sending sensitive data.

Test with consenting people only. Do not store sensitive locations/documents. Never
use output to declare a route/environment safe or replace mobility assistance.
Shared-account viewing is supported; cross-user sharing is not. Real two-user direct Supabase RLS/private Storage tests passed only in the
separate authorized disposable project. Physical-device deployment remains untested.

Three retired Q&A records remain unused in the ignored legacy artifact, as explicitly
requested by the user. They await one-time authorized migration, not an application
fallback or second memory database. See supabase/LEGACY_DATA.md.
