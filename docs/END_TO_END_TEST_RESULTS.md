# End-to-end follow-up — 21 November 2026

| Check | Actual result |
|---|---|
| Python | PASS 75; 3 explicit opt-in cases skipped |
| JavaScript | PASS 23 |
| Dashboard production build | PASS; initial sandbox file denial resolved by approved host build |
| Native core / syntax | PASS 20 core checks; C#9 10 files zero errors; Unity APIs validated by actual editor import separately |
| Android phone | PASS build/signature; hybrid WebView publisher, not native CameraX; no phone physical test |
| Disposable backend smoke | PASS real startup, dashboard and anonymous private-route denial; child stopped |
| Synthetic RTP/OCR/YOLO/memory/speech | PASS real encoded generated-sign frames and disposable Supabase; EN/FR typed and Vosk/Piper answers; no Gemini calls |
| Unity | FAIL player build, exit 1; editor import, CPU model and sample scenes passed |
| Quest | PASS authorized USB, existing signed package and startup; fresh camera/inference/depth/audio pending user action |
| Hotspot / real RTP viewer | BLOCKED: hotspot not established, no current verified backend URL configured on device; no public media test |
| Gemini Live | NOT-RUN; legitimate zero-cost compatible model entitlement not confirmed |

Fresh synthetic metrics in `evidence/test-results/quest-followup-synthetic-pipeline.json`: received 29.61 FPS; EN/FR synthesized speech roundtrip about 4.08/4.28 seconds. The six loopback latency samples have coarse timing (reported median zero); do not use them as physical camera or network latency benchmarks. Source is a rendered sign, speech input is synthesized. No human microphone, room, object, distance or navigation accuracy claim.

Remaining user actions: verify active Unity Personal in Hub; press A in the already launched Quest's local mode and report real FPS/labels. Keep the app open. Do not change headset settings. After a trusted disposable HTTPS endpoint and consented real publisher exist, check changing viewer frames and counters before marking WebRTC PASS.
