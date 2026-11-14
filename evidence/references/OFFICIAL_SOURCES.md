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
