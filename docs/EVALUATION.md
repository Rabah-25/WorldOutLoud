# Reproducible evaluation protocol

Do not populate this document with guessed performance or invented user feedback.
Synthetic test outputs belong in VERIFICATION.md; device trials are separate.

## Capture and processing comparison

With consenting static signs, moving objects, dark scenes and deliberate blur,
compare save-all versus the current gate, CLAHE on/off, Tesseract EN/FR quality,
and available pretrained detectors on the SAME held-out sequence. Record hardware,
OS, model/version/hash, resolution, input FPS, inference FPS, saved count, rejection
reasons, storage bytes, median/p95 latency and failures. Current thresholds are
initial engineering choices, not experimentally optimized values.

## Search quality

Create at least 20 English and 20 French questions with manually labeled relevant
observation IDs. Include paraphrases, translated queries, absent evidence and time
bounds. Evaluate current Supabase PostgreSQL full-text search with recall@3,
precision@3, MRR and query latency. Only compare a future pgvector search after real
multilingual embeddings and a Supabase migration exist; semantic retrieval is not
currently implemented. Keep evaluation questions separate from threshold tuning.

## Answer accuracy

For current/past scenes and OCR signs, label factual correctness, evidence support,
uncertainty for absent evidence, language and prohibited safety claims. Compare
evidence-only and Gemini under identical observations. Record provider/model and
quota errors. Never score a syntactically successful API response as factual accuracy.

## Streaming / Quest

Measure glass-to-glass latency using a visible clock, packet loss, reconnection,
ten-minute CPU/memory/temperature and phone/headset battery change. Compare WebRTC
with one feasible alternative before claiming performance superiority. Measure Quest
distance error against tape-measured objects at multiple ranges and surfaces;
include unavailable depth as failure, never as zero meters.

## Accessibility and feedback

Test keyboard-only operation, screen reader labels/status, large text, EN/FR voices,
permission denial and network interruption. Recruit only consenting participants.
Record anonymized task completion and their exact feedback with permission.
No visually impaired participant or user feedback has been claimed here.

Evidence directory: save consent-safe screenshots/logs and CSV results under a
reviewed root evidence/ folder. Do not commit secrets, raw personal images or audio.
