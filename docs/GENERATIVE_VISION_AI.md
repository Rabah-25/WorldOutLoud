# Gemini visual intelligence

The primary provider is `gemini-3.5-flash-lite` (`GEMINI_VISION_MODEL`). The primary audio-to-audio interface is `gemini-3.8-live` (`GEMINI_LIVE_MODEL`). No local vision-language inference server is used.

Selected useful Quest frames still go through OpenCV, YOLOv9t, Tesseract and mandatory face redaction. Image-conditioned `/api/ask` sends only the selected redacted image plus authorized timestamps/OCR/detections when the user has explicitly enabled cloud-image consent. Supabase remains the sole persistent multimedia memory; current RAM frames never borrow stopped/archived evidence. Missing evidence, invalid depth and stale images remain unavailable.

`backend/services/assistant/gemini_policy.py` requires a fresh owner-verified Free-account receipt bound to the actual backend key before any provider request. A key or enable flag alone does not prove eligibility. Request counts persist locally as quota metadata without images, speech, passwords or user content. Published limits are not substituted for actual account quotas. No paid fallback, paid tools, cloud search grounding, infinite retry or local replacement model is enabled.

Provider availability requires a successful real handshake/request; eligible configuration reports `ELIGIBLE_NOT_TESTED`. Quota/429 responses are handled immediately without automatic retries. Duplicate identical image questions are suppressed for30seconds within the same owner only. A global single-in-flight vision request limits contention; response timeout20seconds. See [restoration report](GEMINI_ARCHITECTURE_RESTORATION.md) for the account blocker and [receipt template](GEMINI_FREE_TIER_RECEIPT.example.json).
