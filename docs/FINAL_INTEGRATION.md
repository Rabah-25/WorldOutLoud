Current architecture: Quest Unity is the only native target; phones use the existing browser dashboard/PWA. See MOBILE.md and PROJECT_COMPLETION_STATUS.md; historical results below are not new completion criteria.

# Final integration evidence ? 2026-11-15

This delivery has working local models and genuine disposable Supabase integration.
It is still a partial system: native Quest execution and Gemini conversation are
blocked. Source, compilation, automated checks and physical execution are distinct.
The original phone requirement remains until the professor explicitly changes it.

## Completion matrix

| Component | Status | Executed evidence / remaining gate |
|---|---|---|
| OpenCV selection, OCR and CPU YOLOv9t | VERIFIED locally | Real model inference, EN/FR rendered cards, duplicate/orientation tests; physical camera sequence pending |
| Supabase Auth, private images, Q&A and vector search | VERIFIED in disposable Free project | Two real users, direct RLS/Storage isolation, actual retention deletes; production backfill not run |
| Browser continuous WebRTC/backend | VERIFIED synthetic integration | Actual encoded RTP, OCR/vector save/retrieve/Q&A; physical Android transport not tested |
| EN/FR evidence answers and intent routing | VERIFIED automated/integrated | Current/memory routing, OCR, position, supported objects, safety/uncertainty; no general scene reasoning claim |
| Local Vosk/Piper speech | PARTIAL | Actual synthesized-input STT/TTS and persisted Q&A; physical mic, speaker and noise testing NOT-RUN |
| EN/FR mobile dashboard/PWA | PARTIAL | Production bundle, JS tests, 390px screenshots; physical installation/accessibility study NOT-RUN |
| Quest PCA/YOLO/depth/WebRTC/audio source | IMPLEMENTED BUT UNVERIFIED | Native core compiled and source syntax checked; Unity API compilation, APK and device BLOCKED |
| Gemini regular/Live | BLOCKED | Models.list HTTP 200 only; free-tier entitlement/model generation and conversation not tested |
| Human feedback and broad accuracy | NOT IMPLEMENTED | No recruited participants or independent held-out dataset |

## Actual new implementation

Bilingual explicit intents route current versus historical questions. Read answers
use the most relevant readable evidence, rather than concatenating unrelated signs.
Distance requires a unique target and fresh native depth; server image boxes never
invent meters. Unsupported door/stair/activity questions and safety questions admit
limitations. Historical locations use observation timestamps, not invented room names.

The latest received frame lives briefly in bounded RAM for current questions,
independently of storage selection. A current answer does not force saving a duplicate
image. Historical memory remains in Supabase only. HTTP API responses use no-store.
Semantic retrieval combines model vectors and keyword evidence, deduplicates IDs,
and retains searchability of old records without embeddings. No silent backfill.

Local browser speech uses an audio worklet, 16 kHz bounded PCM capture, Vosk,
evidence/optional regular Gemini and 24 kHz Piper playback. Stop aborts capture,
requests and playback. Late permission/answer callbacks cannot restart a stopped turn.
Quest source now isolates reconnect tasks and cancels stale session work; permission
logic waits for camera/microphone decisions. These changes still need Unity/device tests.

## Real Supabase tests and data preservation

After explicit authorization, a second Free project was created only after the
signed-in dashboard confirmed Free Plan, spend cap, no payment methods and one
existing project. Both migrations were applied there with an isolated CLI workdir.
Two synthetic users and generated JPEGs were used; no emails or personal images.
The original production project/link and existing records/images remain preserved.
The three retired local Q&A records remain preserved pending migration.

All three real cloud tests passed (167.43 seconds). Expanded semantic checks then
passed separately (32.94 seconds). They cover authenticated vector writes, cross-
language retrieval, hybrid ranking, filters, malformed inputs, direct two-user and
anonymous RLS/Storage denial, expiry visibility and actual byte/metadata cleanup.
A separate genuine provider-signed token trial returned 200 before expiry and 403
after; the temporary disposable Auth TTL was restored. Cleanup stays disabled on
the normal backend. See [CLOUD_TESTING.md](CLOUD_TESTING.md).

## Measured end-to-end experiment

`python -m scripts.run_disposable_checks --pipeline` sent actual encoded synthetic
640x360 video through aiortc into OpenCV, OCR, YOLO and real Supabase. A French query
retrieved the English EXIT ROOM 204 sign. EN/FR typed and synthesized-speech answers
read that actual stored text; Q&A was persisted. Gemini was disabled.

| Measurement | Recorded result |
|---|---|
| Received frames / useful images saved | 78 / 1 |
| Synthetic receive rate | 29.94 fps |
| Same-process RTP latency, 29 matched timestamps | median 16 ms; p95 63 ms |
| OCR / detector | 209.49 / 158.66 ms |
| Image upload / total save | 908.14 / 1672.98 ms |
| Embedding / vector write | 32.59 / 378.19 ms |
| Semantic query | 3654.66 ms |
| EN / FR typed evidence answer | 2695.27 / 2132.46 ms |
| EN / FR synthesized speech round trip | 5161.09 / 3171.20 ms |
| Wall / process CPU time | 30.35 / 16.25 s |
| Peak Python worker working set | 902.39 MiB |

Loopback transport is not phone/Quest glass-to-glass latency. Memory/CPU excludes
Piper child processes, whole-system/GPU usage and headset thermals. French Vosk
returned ?lit le panneau? for synthesized ?Lis le panneau? (homophone). No physical
microphone accuracy or human listening score is inferred.

The tiny three-public-image detector experiment gives class-presence precision .8,
recall 1.0 at .3/.45 thresholds; precision 1.0, recall .5 at .6/.8. These are
provisional AI-assisted annotations, not independent human ground truth or box mAP.
Do not generalize them. The local multilingual retrieval test is only four authored
pairs. See [EVALUATION.md](EVALUATION.md) for the required larger evaluation.

## Toolchain and blockers

Official ADB 37.0.1 is installed under ignored tools/android; no attached devices.
Unity Hub 3.22.6 is installed, but no activated Personal license or Editor is verified.
Pinned Unity 6000.3.0f1 (d1870ce95baf), Android Build Support/SDK/NDK/OpenJDK,
Meta XR Core/MRUK 85, Inference Engine 2.2.1 and WebRTC 3.0.0 remain the documented
build target. Native core tests and syntax checks do not resolve Unity APIs.
No Unity compilation, APK, depth calibration, raw Quest stream or headset audio test.
Follow [quest/README.md](../quest/README.md); use only eligible free Personal licensing.

Gemini's real authenticated model catalog responded, but catalog visibility is not
free-tier entitlement. No generation, Live handshake or cloud visual/audio input was
sent. Google AI Studio tier verification and a compatible free model remain blocked.
Evidence-only answers and local speech do not require that provider.

## Reproduce and review

Use the existing ignored .env; do not overwrite its credentials. See README for
startup, [SPEECH.md](SPEECH.md) for pinned models and [DEMO.md](DEMO.md) for the demo.
Run `python -m scripts.collect_evidence` for every local check; root evidence/logs
and local-summary.json contain the final command exits/counts. Live tests are
separate opt-in destructive tests against the disposable target only.

Changes stay on feature/initial-build; PR #1 remains draft and is not merged.
CI is manual-only to avoid unsolicited billed runs. All continued work is AI-assisted;
students must review the actual commits and record their real contributions.

Final local collector result: 63 Python tests passed, 3 opt-in cloud tests skipped
locally; 11 JavaScript tests passed; 11 compiled native core checks passed; eight
C# source files parsed without syntax errors. Frontend production build, pinned
model inspection, synthetic selector experiment, credential scan, Python compile
and SQL grammar check all exited zero. One existing Starlette/AnyIO deprecation
warning remains. The three skipped cloud cases passed in the separate real run.

Historical diagnostic caveat (retained from the prior delivery): an earlier
temporary server launch inherited the regular cleanup credential through dotenv
despite an empty Windows override. It was stopped and replaced by an explicitly
worker-disabled process. No assertion that this brief prior normal worker activity
deleted nothing is made. The later real destructive tests described here targeted
only the newly authorized disposable project.

## Native build update ? 2026-11-16

Unity Android compilation and an actual ARM64 IL2CPP APK now passed. The original
Meta scenes passed script validation and the converted model ran on a synthetic
CPU tensor. Physical Quest tests remain NOT-RUN. The dated
[build report](QUEST_BUILD_20261116.md) and quest-apk-20261116.json supersede
earlier toolchain/APK blockers; they do not establish camera, depth, GPU or audio
runtime success.
