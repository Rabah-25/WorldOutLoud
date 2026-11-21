# Current requirements and state

Supabase exclusively provides persistent database, Auth, private multimedia storage
and memory. The latest architecture correction supersedes earlier storage choices.
No local database or storage fallback is an intended or supported runtime option.

| Requirement | Current state |
|---|---|
| Profiles, devices, camera sessions | Supabase migration + owner-scoped RPCs; real disposable cloud PASS |
| Selected frame metadata, OCR, objects, confidence, valid ranges | Supabase PostgreSQL and private Storage upload protocol; real disposable writes/retrieval PASS |
| Auth identities and user isolation | Supabase Auth validation, user JWT/RLS, scoped streams/native/Live; real two-user direct RLS PASS |
| Image deletion and retention | Durable leased cleanup + Storage API deletion + metadata finalize/retry/orphan scan; real disposable bytes/metadata cleanup PASS |
| Historical search | PostgreSQL FTS + multilingual 384D pgvector hybrid search; real disposable PASS |
| Q&A and supporting evidence | Supabase questions/evidence relations with safe deleted references |
| Connection/quota failures | Explicit errors/backoff/unconfirmed-save state; no alternate persistent destination |
| Quest camera / YOLOv9t / depth / continuous WebRTC | Native Unity source; actual ARM64 IL2CPP APK build PASS; latest physical camera/depth/media acceptance NOT-RUN |
| Gemini / Live / EN-FR speech | User-scoped evidence access and Supabase history; protocol mocks pass; Vosk/Piper actual synthesized EN/FR PASS; Gemini/headset NOT-RUN |
| OpenCV selection and image improvement | Preserved, bounded RAM processing, selected JPEG size cap |
| EN/FR OCR | In-process/CLI Tesseract; four actual rendered-card recognitions PASS; physical-sign evaluation pending |
| Dashboard | Supabase login/refresh/logout; responsive camera/view/search/history/deletion preserved |
| Semantic search | Local multilingual ONNX retrieval 4/4 authored cases; additive pgvector RPCs implemented; actual authenticated cloud vectors and isolation PASS |
| Android phone | Responsive browser dashboard, optional PWA and existing browser-camera WebRTC; no APK installation. Professor acceptance of browser-based phone capture remains pending |
| Evidence and academic integrity | Honest mock/grammar/compiled/device distinctions; AI assistance disclosed |
| Legacy Q&A | Three records preserved unused at user's request until authorized Supabase migration |

Source assignment remains the professor's two-page multimedia project PDF. The
unreadable portions of the original master prompt are not treated as invented
instructions. The current explicit correction is the storage source of truth.

The dated completion matrix in FINAL_INTEGRATION.md supersedes older blocked-cloud notes above.

The Quest APK is the only required native artifact. This explicit architecture decision supersedes earlier phone APK proposals; completed withdrawn work is preserved in Git history.
