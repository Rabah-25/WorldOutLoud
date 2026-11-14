# Component delivery report

| Component | Implemented code | Local compilation / tests | Real device / provider |
|---|---|---|---|
| Unity project and scene/APK generator | Pinned official bootstrap and settings | Bootstrap and hashes PASS; C#9 syntax PASS | Unity/APK BLOCKED |
| PCA + continuous WebRTC | Native camera texture and video track | Syntax only | Camera and Android encoder NOT-RUN |
| YOLOv9t | Frozen tensor input, GPU worker, async outputs | ONNX hash/schema/checker PASS | Unity inference/FPS/accuracy NOT-RUN |
| Box/freshness/depth math | Production platform-independent core | Compiled C#; 11 checks PASS | Physical range accuracy NOT-RUN |
| Depth API | Saved pose, viewport rays, range rejection | Compared against pinned SDK source; no Unity type check | Current-depth approximation; dynamic scenes NOT-RUN |
| EN/FR microphone/speaker | Native PCM capture/playback, interruption and recovery | Syntax only | Audio routing/echo/interaction NOT-RUN |
| Gemini Live | Proxy + native client + historical-memory tool | Python compiled; protocol mocks PASS | Legitimate real model access NOT-RUN |
| Speech fallback | Vosk → regular Gemini/evidence → Piper | Python compiled; mocked service test PASS | Local models/binaries/provider unconfigured |
| Backend OpenCV/memory | Preserved selection; Supabase-only Auth/DB/private Storage | Real synthetic RTP; storage/Auth/cleanup contract mocks PASS | Actual Supabase and Quest/Android source BLOCKED |
| Retention/deletion | PostgreSQL durable jobs, Storage API removal, metadata finalize and orphan scan | Grammar and failure/retry mocks PASS | Actual file + DB deletion NOT-RUN |
| Evidence | Root reports, references, experiments, matrix, defense | Actual logs/measurements and browser screenshot | No fabricated hardware result or feedback |

Syntax is not Unity API compilation. Core .NET checks cover only production
geometry/freshness math. ONNX validation is not converted-model execution on Quest.
Provider mocks do not prove Gemini Live works.

Remaining gates: eligible free Unity + Android toolchain, package resolution, scene
generation/APK build, physical camera/depth/video/thermal/audio trials, verified
free-only Gemini model access, local speech model configuration, real Supabase
migration/Auth/RLS/Storage/retention validation and the professor's Android decision.

No billing activation, paid cloud/relay/build or modification of main/dev is authorized.
PR #1 remains draft and must not be merged automatically.
