# Official sources reviewed 2026-11-14

| Technology | Official reference | Project use |
|---|---|---|
| CameraX | https://developer.android.com/media/camera/camerax | Proposed native Android camera path; not a Quest PCA substitute |
| Pinned Unity release | https://unity.com/releases/editor/whats-new/6000.3.0f1 | Actual available editor release; compilation here remains NOT-RUN |
| Meta camera sample | https://github.com/oculus-samples/Unity-PassthroughCameraApiSamples/tree/3baac1a1a53aa00af3f639425914f14238a97f84 | CameraViewer scene, XR settings, model and coordinate conventions |
| PCA | https://developers.meta.com/vr/documentation/unity/unity-pca-documentation/ | Real camera texture, frame timestamp and pose |
| Inference + YOLOv9t | https://developers.meta.com/vr/documentation/unity/unity-pca-sentis/ | Identifies pretrained yolov9-t-converted.pt provenance and sample conversion |
| Depth | https://developers.meta.com/vr/documentation/unity/unity-depthapi-overview/ | Approximate spatial sampling, not box-size distance |
| Unity WebRTC requirements | https://docs.unity3d.com/Packages/com.unity.webrtc@3.0/manual/requirements.html | Unity 6000.3, ARM64/IL2CPP and Android build settings |
| Unity WebRTC lifecycle | https://docs.unity3d.com/Packages/com.unity.webrtc@3.0/manual/videostreaming.html | VideoStreamTrack and WebRTC.Update |
| WebRTC deprecation | https://github.com/Unity-Technologies/com.unity.webrtc | Maintenance risk; do not hide dependency status |
| aiortc | https://github.com/aiortc/aiortc/tree/main/examples/server | SDP/video receive and relay reference |
| Gemini Live | https://ai.google.dev/gemini-api/docs/live | PCM formats and bidirectional audio/image sessions |
| Live WebSocket protocol | https://aistudio.google.com/docs/live-api/get-started-websocket | Server proxy setup, realtimeInput and serverContent |
| Live tools | https://aistudio.google.com/docs/live-api/tools | Explicit historical-memory tool responses |
| Gemini pricing | https://ai.google.dev/gemini-api/docs/pricing | Verify account/model free tier before enabling; not a $0 guarantee for paid accounts |
| Supabase storage | https://supabase.com/docs/guides/storage/security/access-control | Private bucket and RLS |
| Supabase Auth validation | https://supabase.com/docs/reference/python/auth-getuser | Provider-validated identities, not unverified JWT claims |
| Supabase deletion | https://supabase.com/docs/guides/storage/management/delete-objects | API deletes actual objects; SQL metadata deletion is insufficient |
| Supabase FTS | https://supabase.com/docs/guides/database/full-text-search | PostgreSQL keyword search, not semantic similarity |
| Supabase Free limits | https://supabase.com/pricing | Verified limits recorded in docs/COST_AND_PRIVACY.md |
| OpenCV | https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html | CLAHE contrast enhancement |
| Tesseract | https://tesseract-ocr.github.io/tessdoc/ | Local OCR and language data |
| Vosk models | https://alphacephei.com/vosk/models | Optional EN/FR local STT, model-specific licenses |
| Piper | https://github.com/OHF-Voice/piper1-gpl | Optional local TTS; GPL engine, check voice licenses separately |

Sources justify implementation choices. They do not prove this application compiled,
ran on Quest or outperformed an alternative. Model/provider names in online examples
are not treated as proof that the team's account can access them.

## Additional integration sources (2026-11-15)

- Supabase key migration: https://supabase.com/docs/guides/getting-started/migrating-to-new-api-keys
- Supabase vector columns: https://supabase.com/docs/guides/ai/vector-columns
- pgvector upstream: https://github.com/pgvector/pgvector
- Multilingual model revision/model card (Apache2): https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42
- Tesseract data and license: https://github.com/tesseract-ocr/tessdata_fast
- tesserocr runtime: https://pypi.org/project/tesserocr/2.13.0/
- PWA installability: https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable

Pretrained models are downloaded as ignored build/runtime assets, not user memory.
The fetcher checks known model/language hashes; no paid inference API is involved.

## Local speech and tooling sources

- Pinned speech voices/model cards: https://huggingface.co/rhasspy/piper-voices/tree/6b9cfaacb4fb2e02a9621227e3c1a48bec9710c3 (Ryan CC BY-NC-SA4.0, Siwis CC BY4.0).
- Vosk official models: https://alphacephei.com/vosk/models
- Android official platform-tools: https://developer.android.com/tools/releases/platform-tools
- Unity Editor archive: https://unity.com/releases/editor/archive
- Unity Hub command line: https://docs.unity3d.com/hub/manual/HubCLI.html
- Gemini model catalog: https://ai.google.dev/api/models (metadata is not generation entitlement).

Runtime pins and hashes are enforced by scripts/fetch_speech_assets.py. Free-plan
verification used the signed-in Supabase organization dashboard, not API-key
extraction. User screenshots do not expose billing/account identifiers.

2026-11-16 native recovery sources: Meta Core85 release notes at
https://developers.meta.com/vr/downloads/package/meta-xr-core-sdk/85.0/ and
Meta-published Core85 metadata at https://packages.unity.com/com.meta.xr.sdk.core .
The installed pinned SDK source provided the exact WebRTC GatheringState and
Meta/OpenXR application-validation APIs. See the dated build report for real results.
