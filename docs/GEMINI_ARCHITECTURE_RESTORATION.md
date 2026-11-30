> Historical22November report. [Current24November configuration and actual provider/APK verification](GEMINI_FREE_TIER_VERIFICATION.md) supersedes the blocked status below. Current voice model: `gemini-3.8-live`.

# Gemini architecture restoration - 22 November 2026

## Current result

The agreed Gemini implementation is restored in source. **Provider acceptance is BLOCKED**: the available browser opens AI Studio at Google sign-in, so this project's actual Free tier, billing attachment, enabled models and model-specific quotas cannot be verified. The existing backend key is present but never printed; key presence is not eligibility. No real Gemini request was made. No account was signed out, upgraded or linked to billing. No production Supabase operation or headset operation was performed.

Implementation commit `d045485`; subsequent commit records documentation/evidence. Work remains on `feature/final-ai-network-integration`, [draft PR5](https://github.com/Rabah-25/WorldOutLoud/pull/5). Prior PRs and backups are preserved; no merge or force-push.

## Model selections and data paths

- `GEMINI_VISION_MODEL=gemini-3.5-flash-lite`: selected privacy-processed image and bounded authorized OCR/object/timestamp/context -> Gemini text -> cited EN/FR answer. Current images are fresh transient RAM evidence; historical images are retrieved through the owner-scoped Supabase repository.
- `GEMINI_LIVE_MODEL=gemini-3.1-flash-live-preview`: Quest/browser microphone -> authenticated backend WebSocket -> official Gemini Live -> generated audio -> Quest/browser speakers. API key stays on the backend. The requested preview model is retained exactly; the official page calls it legacy and suggests newer Live models, but no unsolicited model substitution was made.
- YOLOv9t, Meta depth, continuous WebRTC, OpenCV, Tesseract, face redaction, Supabase session/semantic memory and React remain. The only native artifact is the Quest APK; phone users use the browser.

```mermaid
flowchart LR
 Q[Quest camera / YOLO / depth] -->|continuous WebRTC| B[Authenticated FastAPI]
 W[Desktop / Android browser] <-->|private WebRTC / HTTPS| B
 B --> P[OpenCV / OCR / face redaction]
 P --> S[Supabase private images / sessions / vectors]
 S -->|owner-scoped selected evidence| V[Gemini 3.5 Flash-Lite]
 P -->|selected consented current image| V
 Q -->|microphone PCM16 16kHz| B
 B <-->|authenticated provider socket| L[Gemini 3.1 Flash Live Preview]
 L -->|authorized memory / current-context tools| B
 B -->|generated PCM16 24kHz| Q
 B -->|generated audio| W
```

## Removed local provider and fallback audit

Removed active local-VLM configuration, provider routing, inference server launcher, downloader, benchmarks, model-only experiments, startup switches and related tests. All remaining visual generation routes to Gemini or explicitly labelled non-generative evidence. No replacement model or model-specific inference package was added. Genuine earlier measurements were moved under `evidence/archive/unagreed-local-provider` as superseded history, not relabelled Gemini successes.

Final filesystem verification (22 November 2026): the earlier automatic review rejected directory-removal attempts, but the subsequent ownership-checked file-by-file cleanup succeeded. `models/vlm` and `tools/llama` are physically absent:6,093 files /3,381,709,037 bytes removed, shared/global caches untouched. [Exact manifest](../evidence/test-results/final-retired-local-model-removal.json). The prior rejection is retained as historical evidence, not a remaining blocker. [Current build, environment and cloud-test status](archive/FINAL_GEMINI_ONLY_APK_STATUS.md) supersedes earlier readiness/counts below; no new final APK exists.

Voice uses Gemini Live exclusively. Earlier engine-specific setup and results are superseded by the current removal audit.

## Free tier, proof and quota controls

Official documentation was checked for both exact IDs, pricing, Live capabilities/tools and rate limits. Both requested models have documented free-tier input/output pricing. This is **not** proof that this account has access or remaining quota. Google's limits are project/model-specific; RPD resets at midnight Pacific. No daily allowance is invented or copied from a public example. Free-tier content may be used to improve Google's products, so only consented selected redacted images/audio may be sent. Face redaction is not a guarantee against all identifying content.

Before enabling requests, the owner must inspect the matching AI Studio project: Free tier, billing not attached, both model availability rows, actual RPM/RPD/TPM and Live concurrent sessions. Record those verified observations in ignored `tmp/gemini-free-tier.json` using [the nonfunctional template](GEMINI_FREE_TIER_RECEIPT.example.json). It binds the exact backend key's SHA256 and project ID, expires after24hours, and rejects missing/invalid/paid/stale/mismatched proof. Do not put the key or account screenshot in Git/chat. No file claiming verified eligibility was created in this pass.

For separate backend configuration, create ignored `.env.gemini` locally with the existing backend key, the exact two model IDs, `GEMINI_FREE_TIER_RECEIPT=tmp/gemini-free-tier.json`, and enable `FREE_TIER_CONFIRMED`, `ALLOW_CLOUD_IMAGES`, `ALLOW_GEMINI_LIVE` only after verification/consent. If that file is absent, the launcher reads only Gemini-specific fields from the existing `.env`; production Supabase credentials are never copied into the disposable child. Production configuration files were not rewritten.

The local JSON usage ledger stores only counters, request-window estimates and key fingerprint; it is not an image/voice/memory database. It persists daily/RPM reservations across restarts, fails closed if unreadable/unwritable, applies the verified model-specific limits, and conservatively reserves input budget. These are application estimates, not Google's exact token accounting or a view of other apps' project usage. The provider remains authoritative. Run one owned backend process per ledger. On429 there is no automatic retry; Retry-After or conservative next-Pacific-day cooldown is persisted. After reset a new explicit request may proceed. Vision has a20second timeout, one in-flight operation, same-owner30second duplicate suppression and bounded cache. No paid grounding, paid fallback or unlimited retry.

`/api/config` and authenticated `/api/status` expose selected models, eligibility, quota metadata and last actual verification without keys. `available` remains false until a real provider success; an eligible configuration is `ELIGIBLE_NOT_TESTED`. A configured key alone never reports working AI.

## Live, memory and privacy

WebSocket JWT authentication,30second revalidation, owner-specific resumptions, cancellation, one active session/owner, actual-account concurrency cap and resource cleanup remain. Input PCM16 mono16kHz chunks are at most500ms; native/browser output is PCM16 mono24kHz. Application session cap120seconds, audio-byte budget, at most3selected images/session and bounded reconnects reduce quota use; these are not account allowances. The browser stops queued playback on provider interruption and releases microphone/socket/audio nodes on cancel.

The Live image polling loop was removed. Only `get_current_context` and `search_memory` tool requests select images. Freshness/sharpness/redaction/consent are mandatory; privacy failure closes the operation instead of sending raw pixels. Repeated identical last images are suppressed. Historical queries apply time windows such as five minutes ago / il y a cinq minutes and selected session filtering; existing semantic retrieval applies when no session is selected. JWT/RLS repository calls always pin the signed-in owner. Tool results contain bounded metadata, never credentials/storage service keys. Interrupted partial speech is not saved as a completed Q&A.

## Tests and build

The original128 Python tests remain covered with removed-provider-only tests rewritten for equivalent Gemini consent/transport/cancellation/privacy behavior. Added13 Gemini contract/policy tests:141 passed,5 opt-in skipped. Added3 browser Live tests including interruption and late-audio rejection after cancellation:29 JavaScript tests.25 Quest core checks,11 source syntax files, React production build and configured-secret scan passed. Actual signed-out Chrome AI preferences at390/768/1280pixels in EN/FR showed Gemini Live selected and the provider blocker with no horizontal overflow; the backend status was an authored fixture, not real authentication/provider execution. Reproduce with `python -m scripts.verify_gemini_browser` after `npm run build`. These are automated contracts, not genuine provider speech success. A real owned TCP cancellation test remains in the suite.

Actual Unity6000.3.0f1 Android batch compile/load exited0 with zero C# errors. No new player APK was built or installed. Existing verified ARM64 IL2CPP candidate is `quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-Integrated-20261121-230622.apk`, SHA256 `9902c0f744eddc95a7c33ab9af4f4272f5b92e30d3253725c1373ce6ea1af871`, package `org.worldoutloud.quest`. Signature matches the preserved original and authored native inputs still match the release receipt. No Unity runtime source or SDK was changed. The sample private session template now selects Live; an existing headset's private flags are unchanged and must be checked during authorized physical acceptance.

Full preflight actually reverified APK, local OCR/YOLO/embedding engines, network/port and disposable auth/read-only capacity; only Gemini eligibility is blocked. Automatic startup can still serve evidence-only diagnostics and visibly reports that block. No new selected images, questions or observations were written during this restoration. Cleanup stays disabled in the disposable launcher. All old APKs/backups are preserved.

## Real provider and hardware acceptance

`python -m scripts.verify_gemini` records status only. Current result: vision BLOCKED, Live BLOCKED,0 provider requests. Only after valid owner evidence may `--run-provider-tests` execute the bounded authored-image smoke test. Optional `--audio-en` / `--audio-fr` accept consented mono16kHz PCM16 WAVs for real Live input/output; no input audio means NOT TESTED. It does not silently substitute a speech pipeline or claim complete application/device acceptance. No provider outputs or transcripts are fabricated.

Actual EN/FR vision, object/sign/current/history quality, insufficient-evidence generation, real Live EN/FR audio, natural follow-ups, real interruption, reconnect quality, Quest audibility and full authenticated physical workflow are **NOT TESTED**. The blocker is unverified project-specific zero-cost eligibility, not missing source code or a guessed model. Synthetic/provider mocks establish protocol and isolation only. Real provider latency is unknown. No Quest installation, ADB action, firmware/settings/security/certificate modification, production deployment or production Supabase change was performed.

## Official references

- [Requested visual model](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite), [requested Live model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview).
- [Pricing and free-tier data use](https://ai.google.dev/gemini-api/docs/pricing), [project/model rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), [AI Studio account quotas](https://aistudio.google.com/rate-limit).
- [Live capabilities and audio](https://ai.google.dev/gemini-api/docs/live-guide), [Live function tools](https://ai.google.dev/gemini-api/docs/live-tools).
- [Python timezone data on Windows](https://docs.python.org/3/library/zoneinfo.html): added pinned first-party tzdata2026.6 for correct Pacific quota-reset handling; no ML inference dependency was added.

Current same-host transport regression also passed actual encoded changing RTP, pause/resume, republish, owner denial and viewer/publisher shutdown in6.84seconds. It uses synthetic pixels and Auth/Storage contract fixtures, not physical Quest or actual Supabase. The bounded automatic startup test verified real disposable authentication/private APIs and public HTTPS while printing both Gemini gates BLOCKED, then stopped the owned backend/tunnel.

Final receipts: `evidence/test-results/gemini-restoration.json`, `gemini-provider-status.json`, `gemini-unity.json`, `gemini-preserved-apks.json`, `gemini-browser.json`, current preflight/startup status and sanitized `evidence/logs/gemini-*`. All six original/recovery/release APK hashes were rechecked against the preserved inventory. Graphify refreshed the local partial structural map without provider calls; ECC verification-loop and Ponytail guided the checks.
