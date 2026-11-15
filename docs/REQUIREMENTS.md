# Current requirements and state

Supabase exclusively provides persistent database, Auth, private multimedia storage
and memory. The latest architecture correction supersedes earlier storage choices.
No local database or storage fallback is an intended or supported runtime option.

| Requirement | Current state |
|---|---|
| Profiles, devices, camera sessions | Supabase migration + owner-scoped RPCs; real cloud BLOCKED |
| Selected frame metadata, OCR, objects, confidence, valid ranges | Supabase PostgreSQL and private Storage upload protocol; contract mocks pass |
| Auth identities and user isolation | Supabase Auth validation, user JWT/RLS, scoped streams/native/Live; real RLS test BLOCKED |
| Image deletion and retention | Durable leased cleanup + Storage API deletion + metadata finalize/retry/orphan scan; live cloud NOT-RUN |
| Historical search | PostgreSQL FTS, timestamps, labels and info; not semantic search |
| Q&A and supporting evidence | Supabase questions/evidence relations with safe deleted references |
| Connection/quota failures | Explicit errors/backoff/unconfirmed-save state; no alternate persistent destination |
| Quest camera / YOLOv9t / depth / continuous WebRTC | Native source and pinned build generator; Unity/APK/device NOT-RUN |
| Gemini / Live / EN-FR speech | User-scoped evidence access and Supabase history; protocol mocks pass; actual providers/headset NOT-RUN |
| OpenCV selection and image improvement | Preserved, bounded RAM processing, selected JPEG size cap |
| EN/FR OCR | In-process/CLI Tesseract; four actual rendered-card recognitions PASS; physical-sign evaluation pending |
| Dashboard | Supabase login/refresh/logout; responsive camera/view/search/history/deletion preserved |
| Semantic search | Local multilingual ONNX retrieval 4/4 authored cases; additive pgvector RPCs implemented; actual cloud vector execution pending |
| Android | Original phone requirement remains; professor's substitution decision pending |
| Evidence and academic integrity | Honest mock/grammar/compiled/device distinctions; AI assistance disclosed |
| Legacy Q&A | Three records preserved unused at user's request until authorized Supabase migration |

Source assignment remains the professor's two-page multimedia project PDF. The
unreadable portions of the original master prompt are not treated as invented
instructions. The current explicit correction is the storage source of truth.

The dated completion matrix in FINAL_INTEGRATION.md supersedes older blocked-cloud notes above.
