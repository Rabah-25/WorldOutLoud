# Generative visual answering

Selected local candidate: Qwen3-VL-2B-Instruct Q4_K_M, with its Q8 vision projector, on the official llama.cpp b12608 Windows CPU runtime. This is one runtime and one selected model, not another application/database. Actual reported GPU is Intel integrated graphics; no NVIDIA assumption, CUDA install or paid inference. Approximately1.55GB combined weights; exact upstream hashes in scripts/fetch_vlm.py. The earlier ggml-org Q8 transfer repeatedly truncated; its partial ignored chunks are not successful model assets.

Sources: [author's GGUF repository](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF), [model card and Apache2.0 license](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct), [llama.cpp multimodal API](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md), [server API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md). Compared with SmolVLM500M, Qwen offers documented multilingual capability at higher memory/bandwidth cost. SmolVLM metadata was inspected; a second runtime/model was not installed. Full Transformers/PyTorch would add unnecessary framework/memory requirements. No model was trained.

backend/reasoning.py shares the authorized selected/transient redacted images and bounded OCR/object/timestamp context. Real image bytes travel as data:image/jpeg;base64 to the image chat API, not an OCR-only template. Provider order: independently verified/free-consented Gemini, configured local VLM, deterministic evidence fallback. Each answer reports its actual provider and interpretation flag; browser shows model interpretation separately from cited evidence. Distance, safety, unsupported actions/routes and physical-location questions retain conservative deterministic handling. Deleted/other-user observations never enter context through a separate retrieval path.

Limits: one highest-ranked image for local CPU generation, up to3 images for separately verified cloud generation, bounded text evidence from at most3 observations,4096runtime tokens,256maximum image tokens,100generated tokens, one model request at a time,20second inference deadline. Busy/unavailable/OOM/runtime failures return a named error and existing evidence answer; cancellation is propagated. One authenticated loopback listener with an ephemeral key; no public model API, web UI or key embedded in Quest/browser. Model process is owned/stopped by scripts.local_vlm. cache_prompt=false prevents reuse as conversational memory; Supabase remains the only persistent application database. No application images are cached on disk by this provider. Raw model logs are private/ignored and verbosity is reduced.

Known COCO-category claims absent from supplied confident detections are rejected. This is a conservative vocabulary guard, not proof that every generated attribute is correct; it can also reject a negative sentence mentioning an absent category. Prompts treat OCR/images as data, require uncertainty and prohibit identity/safety claims. Field hallucination and language quality require human evaluation. Never describe this prototype as a safety device.

Reproduce assets with `.venv\Scripts\python.exe -m scripts.fetch_vlm`; verify real generation with `.venv\Scripts\python.exe -m scripts.evaluate_vlm`. The latter uses two different authored sign numbers with NO OCR hints plus public fruit imagery and actual YOLO context, EN/FR, latency and owned-process memory/CPU. A fallback is an experiment failure, not successful generation. Check evidence/test-results/integrated-generative-vlm.json for actual execution status; source creation alone is NOT a model pass.

## Actual execution

PASS real CPU inference, not mocked HTTP. Both full weight files passed their upstream SHA-256 checks. The model read `EXIT ROOM 204` in English and `Le texte visible est "EXIT ROOM 305".` in French from two different images with empty OCR context. Object questions also returned actual `local-vlm` outputs containing the detector-supported orange label. These four keyword/image checks establish image-conditioned execution and basic EN/FR behavior, not a representative accuracy score.

| Measurement | Refined actual run |
|---|---|
| Model load after hash verification |2406ms |
| Whole-answer latencies EN sign / FR sign / EN object / FR object |6025.93 /7582.29 /11916.66 /10109.79ms |
| Peak model process working set |2886.42MiB |
| Inference CPU |353.02% on a single-core basis; four CPU threads, no GPU inference |
| First token latency |NOT-RUN; provider uses non-streaming replies |
| Unauthenticated model API |401 actually verified |
| Owned model shutdown |PASS after evaluation |

The initial output was too detailed; its unaltered receipt remains `integrated-generative-vlm-initial.json`. The prompt now asks object questions to omit counts/positions/subtypes/condition. The refined French answer still described an orange as cut in two with some skin intact: the photograph contains an orange wedge and a partially visible orange, so exact subtype/count/attribute grounding is not established. Prompt compliance is imperfect. The application labels this as model interpretation; do not present the keyword PASS as verified descriptive accuracy. The absent-chair probe was rejected by the category guard and fell back; this is not proof that the model itself refused a false object.

PASS one actual model/media overlap experiment: separate client/backend processes, real encoded synthetic video. During a4401.2ms actual model request, received throughput was28.86FPS versus30.38FPS during the immediately preceding2second window; latest-frame age31ms. Moving decoded frames, pause/resume, two publish rounds and cleanup passed. This tiny sequential sample is not a controlled benchmark or a physical Quest test. See `integrated-process-rtc.json` and its separate baseline receipt. Backend/model peaks are separate process measurements, not a measured combined system peak.

The initial full memory/speech integration correctly failed when generation fell back. A diagnostic rerun recorded `LOCAL_VLM_TIMEOUT_OR_UNAVAILABLE` on the English typed turn. Receipts `integrated-vlm-pipeline-initial.json` and `integrated-vlm-pipeline-timeout.json` preserve these failures. The CPU provider's image workload was reduced from up to3 to the highest-ranked image, retaining bounded textual evidence and the20second deadline. The protocol test verifies that older image payloads are excluded; the full pipeline must still independently pass with provider `local-vlm` rather than counting fallback as generation.

## Final integrated execution

PASS actual complete model-enabled software pipeline using existing disposable accountB: private Storage, OCR/YOLO, vectors/semantic/session recall, typed and synthesized-input EN/FR generative answers, Piper PCM and actual Chrome video/AI/history/settings. Typed model replies7298.54/8524.11ms; Vosk/Qwen/Piper9279.31/10081.17ms, output2.61/3.15seconds. French recognition was imperfect (`lit le panneau`) but the answer retained204. Browser response200/local-vlm and three distinct rendered640x360samples in1865ms. This is not a sustained640x360FPS benchmark.

Final CPU image budget256tokens; one selected image. The caller also fetches/redacts only that image, avoiding unnecessary older-image network/CPU work. A unit regression proves an invalid older image cannot block a valid selected image. Bounded text context still covers up to3observations. Reading-specific instructions request recognized writing only. Actual full-pipeline receipt: integrated-vlm-pipeline.json. Model attributes remain imperfect, not independently validated.

Earlier initial-timeout, lexical-guard fallback, quota and browser failures remain in integrated-vlm-pipeline-*.json. A discarded model answer is not successful generation; no guard was removed. The Python test viewer now continuously drains video instead of retaining an unconsumed decoded queue. A brittle fixed700ms pixel comparison was replaced with a bounded requirement for three distinct rendered frames; the authored motion marker runs above the privacy fixture region. Privacy processing remains enabled.

Read-only disposable counts confirmed test accountA at the unchanged200-observation application cap andB at30 before further tests. No old data was purged, quota raised, account reset or configuration rewritten. Existing accountB was explicitly selected for the final run. Both PowerShell demo wrappers accept `-Account B`; Python verification supports `--account B`. Ordinary app authentication is unchanged.

Final separate-process160x120media sample: actual generation2402.74ms; receive30.8FPS; decoded viewer27.88FPS versus29.41decodedFPS in the preceding2second window; latest-frame age0.0ms. This tiny sequential software sample includes viewer redaction cost. It is not a controlled improvement claim,640x360performance or physical Quest acceptance. Earlier512-token measurements remain historical comparison receipts.

The first speech-output failure did not retain its generated answer, so its exact cause is unknown. Later instrumented EN/FR turns passed; an intermediate category-filter rejection remains documented separately. This is not a claim of perfect prompt compliance or that every earlier failure has a proven retrospective cause.
