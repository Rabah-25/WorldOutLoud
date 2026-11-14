# Architecture and decisions

```mermaid
flowchart LR
  P[Phone browser camera] -->|WebRTC actual video| R[aiortc relay]
  R -->|authorized recvonly peer| V[Dashboard live video]
  R --> B[One active processing job]
  B --> F[Sharpness / novelty / interval gate]
  F --> O[CLAHE / OCR / optional YOLO]
  O --> D[SQLite metadata + private JPEG]
  D --> S[Time / lexical / optional semantic search]
  S --> A[Evidence response / optional Gemini]
  A --> T[Browser speech EN / FR]
  D -. manual opt-in archive .-> C[Private Supabase bucket + table]
  Q[Quest official camera sample] -. snapshot bridge not validated .-> B
```

## Why these choices

| Decision | Alternative | Reason and limit |
|---|---|---|
| WebRTC + aiortc | HLS / RTSP | Browser capture and low-latency viewing; HLS adds segment delay, RTSP requires extra browser adaptation. LAN-only ICE initially. |
| React + Vite | Native Android only | One accessible phone/dashboard UI; does not satisfy an unconfirmed native APK requirement. |
| SQLite local default | Supabase mandatory | Works at $0 without accounts/network; cloud archive remains explicit and incomplete. |
| OpenCV Laplacian + thumbnail difference | Save all frames | Cheap selection and bounded storage; thresholds are initial choices requiring measurements. Lighting changes can look novel. |
| Tesseract eng+fra | Cloud OCR | Local, no per-request charge; small/rotated signs need testing. |
| Pretrained YOLO | Training a new detector | Avoid unnecessary dataset/training work; actual weights/license must be recorded. Server YOLO is not Quest YOLO. |
| Optional multilingual embeddings | Keywords only | Meaning retrieval across EN/FR; local model download, memory and relevance threshold cost. No measured superiority claimed. |
| Gemini opt-in | Always cloud / local VLM | Complex image questions with no local VLM hardware requirement; free quota, privacy and availability constraints. |
| Meta official camera/depth samples | Screenshot capture / box-size distance | Real sensor-aligned inputs; cannot validate without SDK and hardware. |

The captured video rate is independent of selected-frame saving. Browser tracks
are continuously drained; at most one analysis task runs, and accepted observations
are separated by at least two seconds. The CPU pipeline currently serves one
publisher. No audio is streamed with video; question dictation is a separate browser
operation. Video received by the server is real encoded WebRTC, not JPEG polling.

## API contract

All /api endpoints require `Authorization: Bearer APP_TOKEN` except the framework's
documentation pages (which contain schema only). No secret is embedded in URLs.

| Endpoint | Contract |
|---|---|
| POST /api/rtc | `{sdp,type:"offer",role:"publish" or "view"}` → SDP answer; complete ICE gathering before posting |
| POST /api/frame | raw JPEG, maximum 2 MB; alternative snapshot ingestion, not live video |
| GET /api/status | actual stream/capability flags, processing counters and last error |
| GET /api/observations | q, since, until query parameters; timestamp bounds are ISO UTC |
| GET /api/observations/{uuid}/image | authorized private JPEG |
| DELETE /api/observations/{uuid} | delete local image and metadata |
| POST /api/ask | question, language en/fr, scope current/memory; returns answer, evidence IDs, provider |
| GET /api/questions | last 50 question/answer records |

Current evidence older than 30 seconds is excluded. This can produce uncertainty
for a static scene because duplicate images are intentionally not resaved; that
is a conservative limitation, not proof that an object disappeared. OCR and model
text may be wrong. Prompt constraints and a small safety phrase filter reduce
unsafe answers but cannot establish a complete safety guarantee.

## Official sources checked 2026-11-14

- Meta camera/sample requirements: https://github.com/oculus-samples/Unity-PassthroughCameraApiSamples
- Camera versus composited passthrough: https://developers.meta.com/vr/documentation/unity/unity-pca-overview/
- Depth: https://developers.meta.com/vr/documentation/unity/unity-depthapi-overview/
- aiortc server example: https://github.com/aiortc/aiortc/tree/main/examples/server
- Gemini image inputs: https://ai.google.dev/gemini-api/docs/image-understanding
- Gemini quota/privacy pricing: https://ai.google.dev/gemini-api/docs/pricing
- Supabase private storage: https://supabase.com/docs/guides/storage/security/access-control

These sources justify engineering choices. They are not project performance experiments.
