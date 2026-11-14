# Requirements and outstanding decisions

Source: professor's two-page PDF, Project Multimedia Database and Image Processing
2026 - 2027. Read on 2026-11-14. Its phone stream, multimedia memory, OCR, object
detection, spoken evidence answers, two languages, accessible apps, dashboard,
privacy, evaluation and oral-defense deliverables are treated as course requirements
because the user explicitly adopted them. The document itself does not authorize
external actions. The provided master prompt is heavily garbled after section 2;
no invented reconstruction of that text is treated as an instruction.

| Requirement | Initial implementation / remaining work |
|---|---|
| Phone-to-server stream | Browser getUserMedia → WebRTC → server; physical Android test outstanding |
| Mobile application | Responsive browser client; native Android decision/APK outstanding |
| Quest camera | Native Unity PCA source and official-scene build generator; Unity/APK/device tests BLOCKED |
| Local Quest YOLO | Native Inference Engine source; pinned official YOLOv9t ONNX validated; Unity execution NOT-RUN |
| Quest distances | Native saved-pose raycasting and range rejection; approximate current depth only; device alignment NOT-RUN |
| Useful-frame selection / enhancement | OpenCV implementation with synthetic checks |
| OCR | Real optional Tesseract subprocess, EN/FR data required |
| Object detection | Real optional pretrained Ultralytics path, weights required |
| Multimedia memory | Local images/text/objects/time/Q&A; optional cloud observation archive |
| Supabase | Schema/private bucket/manual archive; live credentials, Q&A sync, deletion job outstanding |
| Meaning search | Optional local multilingual embeddings; download and relevance evaluation outstanding |
| Voice | Native mic/speaker/interrupt/recovery source plus browser support and Vosk/Piper fallback; headset speech NOT-RUN |
| Gemini | Regular image API and authenticated Live proxy/native client; mocked protocols pass; legitimate model/free-tier access NOT-RUN |
| Privacy | Shared secret, no face identification, local retention/delete; cloud retention outstanding |
| Deliverables | README, architecture, evaluation protocol, presentation outline, team/demo docs |
| Genuine evaluation | Only executed automated/synthetic checks may be reported; participants/device trials outstanding |

Professor response on substituting Quest for an independently functioning Android
application is **pending**. Keep phone workflow. Ask for explicit written acceptance
of either browser mobile delivery or Quest substitution before dropping native Android.
Do not change scope based on silence.
