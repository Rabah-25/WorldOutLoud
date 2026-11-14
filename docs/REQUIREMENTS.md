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
| Quest camera | Official sample integration guide + snapshot component; build/binding/test outstanding |
| Local Quest YOLO | Upstream reference only; not yet integrated or benchmarked |
| Quest distances | Not implemented; null distances, requires aligned valid depth |
| Useful-frame selection / enhancement | OpenCV implementation with synthetic checks |
| OCR | Real optional Tesseract subprocess, EN/FR data required |
| Object detection | Real optional pretrained Ultralytics path, weights required |
| Multimedia memory | Local images/text/objects/time/Q&A; optional cloud observation archive |
| Supabase | Schema/private bucket/manual archive; live credentials, Q&A sync, deletion job outstanding |
| Meaning search | Optional local multilingual embeddings; download and relevance evaluation outstanding |
| Voice | Browser dictation/TTS with typed fallback; headset and hands-free turn-taking outstanding |
| Gemini | Opt-in image question API; key/model/free-tier validation outstanding |
| Privacy | Shared secret, no face identification, local retention/delete; cloud retention outstanding |
| Deliverables | README, architecture, evaluation protocol, presentation outline, team/demo docs |
| Genuine evaluation | Only executed automated/synthetic checks may be reported; participants/device trials outstanding |

Professor response on substituting Quest for an independently functioning Android
application is **pending**. Keep phone workflow. Ask for explicit written acceptance
of either browser mobile delivery or Quest substitution before dropping native Android.
Do not change scope based on silence.
