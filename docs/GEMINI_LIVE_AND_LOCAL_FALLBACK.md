# Gemini Live primary; independent local fallback

Normal voice: Quest microphone / browser microphone -> authenticated `/api/live` -> Gemini Live -> generated PCM audio -> Quest / browser speakers. The existing native client already uses this protocol; backend credentials remain server-only. Incoming PCM16 is mono16kHz, bounded chunks at most500ms; generated PCM16 is24kHz. Original Meta keyboard and Quest capture code are unchanged.

The browser defaults to Gemini Live and supports generated audio, interruptions, cancellation and bounded reconnect/resumption. The server authenticates the first message, periodically rechecks the JWT, isolates resumptions by owner, limits one active session per owner, and closes owned tasks/provider resources. Bounded session120seconds and image budget3 are application safeguards, not Google's account quotas.

Visual input is requested on demand through `get_current_context` / `search_memory`. There is no polling image/video-upload loop. Current images must be sharp/fresh and privacy-processed; saved images are fetched by owner-scoped repository IDs and redacted again. Duplicate last-image hashes are suppressed. Memory tools use selected session/time windows, existing semantic retrieval and JWT/RLS owner scoping. No service-role key is provided to Gemini.

The original Vosk/Piper `/api/speech` fallback predates the removed integration (commit8826b92). It is retained explicitly opt-in; it is not Gemini Live and is not the default launcher/browser conversation. Existing abort, stale-generation rejection and playback cleanup remain. No new speech engine or local vision-language model is introduced. If Live is blocked, normal OCR/object evidence and typed questions remain available and are labelled evidence-only; no provider success is fabricated.

Real provider EN/FR speech, natural follow-up quality, echo, real interruption and headset audibility are NOT TESTED while project eligibility is blocked. Mock protocol tests prove contracts only. See [restoration report](GEMINI_ARCHITECTURE_RESTORATION.md).
