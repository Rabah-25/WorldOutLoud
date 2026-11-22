Current generative integration: see [functional completion](../docs/FINAL_FUNCTIONAL_COMPLETION.md) and [local VLM method](../docs/GENERATIVE_VISION_AI.md). Explain actual image-conditioned model output separately from evidence templates, protocol mocks and physical hardware acceptance. Source/provider claims in the older snapshot below require the current receipts.

Current questions for both students:

- What proves image-conditioned generation? The actual local model read different204/305 sign images with empty OCR context. Stored receipts include image hashes, generated replies, runtime and timing; mocked protocol tests prove a different thing.
- Why this runtime? The laptop has Intel integrated graphics and limited RAM. One pinned CPU llama.cpp process runs a small quantized multilingual Qwen model, with a single image/request, bounded context/output/deadline and an ephemeral loopback credential. No new training or paid API is needed.
- What happens on failure? The actual provider/error is displayed; deterministic evidence remains available. A rejected model answer or correct OCR fallback is not a successful generative turn. A vocabulary guard can also produce false positives, so independent quality review is still needed.
- Is the speech result physical acceptance? No. Actual Vosk/model/Piper operated on synthesized EN/FR input and produced PCM output; headset microphone, echo, interruption and audibility require the owner later.
- Does HTTPS guarantee video? No. The actual selected host/host UDP pair proves only the stated software topology. Physical hotspot association and different-network TURN/direct reachability remain separate gates.
- Why did disposable saving stop? Test accountA reached the unchanged200-observation application cap. The existing accountB permits further tests; no quota increase, production write, global cleanup or paid project was used.

Current run: see [software/hardware matrix](../docs/PROJECT_COMPLETION_STATUS.md) and [presentation script](../docs/FINAL_PRESENTATION_DEMO.md). Explain that source compilation, generated encoded video, real disposable cloud and physical sensor validation are separate evidence categories. Android phones use the browser dashboard; physical browser acceptance remains pending. No real Gemini generation, physical hotspot or cross-network RTP success is claimed.

# Professor defense guide

## What the project does and what is unverified

The tested local backend receives real encoded synthetic video, selects useful frames,
stores images/text/object metadata and retrieves evidence. Native Quest source now uses
official camera/model/depth APIs, continuous WebRTC and voice/session integration.
Unity compilation, APK creation and physical install/launch passed. Physical camera,
YOLO/depth/audio and Gemini generation remain NOT-RUN; disposable Supabase and local
models passed. Source creation is not a successful end-to-end device demonstration.

## Questions both students must answer

1. **Why isn't YOLO the image-selection system?** Detection recognizes trained object
   categories. OpenCV separately checks sharpness, novelty and save interval, enhances
   dark frames, and runs OCR; those jobs remain active for received Quest/Android video.
2. **How does a box become a distance?** Normalize model coordinates, flip image Y for
   viewport rays, use the frozen frame's camera pose, sample valid depth hits inside
   the box, reject movement/discontinuities and report median or null. Current depth
   is not exact historical depth; no size-based distance or safety assertion is made.
3. **What is actually streamed?** The raw PCA texture copied to a native RenderTexture
   becomes a WebRTC video track. It is not screen casting and not JPEG polling. Selected
   JPEG images for Gemini are a different, lower-rate reasoning input.
4. **Why can video and inference interfere anyway?** Independent routines and async
   readback remove explicit waiting in the video loop, but both share GPU/thermal limits.
   Only the device experiment can establish smooth combined performance.
5. **What happens to stale detections?** Capture age, inference age, tracking and motion
   gates reject results; local context expires and backend validates timestamp/box/range.
   Null range is uncertainty, not absence of obstacles.
6. **Where are secrets?** Supabase Auth supplies user JWTs; the backend verifies them
   through Auth and sends them to RLS-protected PostgreSQL/Storage. Browser/Quest tokens
   stay in RAM. The sb_secret cleanup key is sent in apikey and remains server-side, as do provider credentials.
   Streams, native context and Live resumption are scoped by validated user ID.
7. **Does Live work?** Protocol simulation passes; legitimate Gemini model access and
   actual headset conversation are NOT-RUN. Model names are configured, never presumed.
8. **What is the fallback?** Local Vosk recognizes EN/FR turns, regular Gemini/evidence
   answers, Piper speaks. Actual Vosk/Piper models passed synthesized EN/FR round trips; physical audio remains untested and fallback is not Live.
9. **What is stored and deleted?** Selected private JPEGs, metadata and Q&A live only in
   Supabase. A DB intent precedes upload. RLS hides expired/deleting data; a durable leased
   worker deletes bytes via Storage API, then metadata. Retries/orphan reconciliation
   are implemented; actual byte/metadata retention passed only in the separate authorized disposable project. Three legacy Q&A records
   remain unused pending migration at the user's explicit request.
10. **What proves the technology comparisons?** Official references justify design;
    reproducible synthetic checks provide limited measurements. No invented alternative
    benchmark, participant feedback, Quest timing or OCR accuracy is presented.
11. **Why keep Android?** The written phone requirement remains until explicit professor
    approval changes it. Phones use the existing responsive browser dashboard and
    browser camera/WebRTC; academic acceptance remains pending. No phone APK is required.
12. **Who wrote this?** Initial and continued code is AI-assisted. Students must review,
    run, explain and record their real commits; no invented contribution attribution.

Student 1 leads native Quest/mobile/dashboard review; Student 2 leads backend/vision/
retrieval/cloud review. Both own integration and oral explanations. Do not merge the
draft PR until the recorded implementation and outstanding gates are understood.

## New integration questions

**How do you prove meaning retrieval rather than keyword matching?** The actual
MiniLM/ONNX test ranks French queries against English descriptions using cosine
similarity. Three correct top1 pairs have zero shared words. Four pairs are too few
for general quality claims, and real cloud vector execution and owner isolation passed separately in the disposable project.

**Why is an additive migration required?** The original tsvector column stores word
indexing, not semantic embeddings. The new migration adds 384D vectors and scoped
RPCs without replacing observations/images. The user explicitly approved the additive migration and it was applied; owner-token writes and isolation passed in the separately authorized disposable project.

**How are mirroring and rotation handled?** Default transmitted analysis pixels are
unmirrored. Source corrections unmirror then rotate clockwise. Front-preview CSS
mirroring is separate. Asymmetric pixel tests cover all eight combinations.

**Why did the cleanup verification need a new flag?** On Windows an empty environment
setting can remove the variable, letting dotenv reload it. CLEANUP_ENABLED=false is
an explicit gate before credential acquisition; tests verify it cannot be overridden
by merely having a valid key. Never run destructive retention tests on existing data.

**What object classes are actually supported?** The pinned model has80 official
classes. There is no tested door-state/stair/activity detector, no face recognition,
and no reliable obstacle-free-route inference.

**Does the real end-to-end trial prove the headset works?** No. The trial encoded
a synthetic card, ran actual OCR/YOLO, saved private data/vectors and Q&A in Supabase,
and synthesized/transcribed/spoke PCM with real local models. It did not capture a
physical camera or microphone or play through a headset. Same-process RTP latency
cannot be presented as glass-to-glass Quest latency.

**What does the detector score mean?** Three public images, provisional AI-assisted
class-presence labels and threshold sensitivity. It is not independent human
ground truth, box mAP or a representative performance benchmark.

## Native build update ? 2026-11-16

Unity Android compilation and an actual ARM64 IL2CPP APK now passed. The original
Meta scenes passed script validation and the converted model ran on a synthetic
CPU tensor. At this earlier build snapshot physical tests were NOT-RUN. The dated
[build report](../docs/QUEST_BUILD_20261116.md) and quest-apk-20261116.json supersede
earlier toolchain/APK blockers; they do not establish camera, depth, GPU or audio
runtime success.

## Device and HTTPS evidence added 16 November 2026

The native ARM64 IL2CPP APK now compiles and is installed on the physical Quest_3S
as an ordinary user application. Installation, update, launch and idle rendering
were measured; actual consented camera/YOLO/depth/audio remain NOT-RUN. Activity
launch time (522 ms) is distinct from SDK app-load telemetry (29.87 s). Idle render
FPS (~72) is not an inference benchmark. See [device report](../docs/QUEST_DEVICE_20261116.md).

An approved temporary public HTTPS tunnel to an isolated disposable-project backend
passed actual Supabase login, private reads and encoded synthetic 320x240 video.
Its media was same-computer host ICE, not a cross-network or Quest-camera test.
The root deployment can now serve the built React dashboard with the API on one
origin. It still needs permanent compute and a verified zero-spend relay strategy.
Production Supabase and headset system configuration were not modified.

## Physical camera repair — 17 November 2026

Actual Quest camera capture now passed: 22.68–23.98 FPS in snapshots, more than
2,600 copied frames, and hundreds of completed GPU inferences. Warm inference was
171.89–180.60 ms. Rendering dropped to 33–54 FPS, matching the user's lag report.
Latest sampled object/depth counts were zero; execution is not object accuracy.
See [camera repair and limits](../docs/QUEST_CAMERA_REPAIR_20261117.md).

The SDK resume assertion, disabled-component frame-rate requirement and repeated
permission request/pause were fixed through application code. A frame-sliced lag
mitigation APK compiled and passed its real model contract but has not been installed
or benchmarked because the Quest disconnected from USB. Stock Android TLS reached
the temporary HTTPS backend with HTTP 200. The account-A publisher remained absent
and RTP counters zero; HTTP 409 was preserved. Shared authenticated free STUN settings
and a mapped candidate are verified, not a successful different-network stream.
