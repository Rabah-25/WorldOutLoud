# WorldOutLoud production completion, 30 November 2026

## Production storage recovery

The owner authorized removal of the 200 orphaned observations previously identified. Read-only inspection confirmed all 200 belonged to the configured owner, predated the previous report’s cutoff, and had no matching Storage object or cleanup job. Three evidence rows referenced the observations. The dependent object rows were exported to an encrypted, Windows-user-bound local archive before cleanup.

One database transaction locked the reservation path, checked the exact observation, evidence and dependent object IDs, detached the three evidence links, and deleted the 200 observations. It verified the complete question and answer table and Storage fingerprints before committing. Read-only verification found zero targeted rows, three detached links with their original reference retained, all 179 question-and-answer records, zero image objects, and 200 available owner reservation slots immediately afterward. The operation uploaded no fixture or replacement image. Project schema and RLS policies were unchanged.

## Gemini Live

The backend previously disconnected immediately when Gemini sent `GoAway`. A notice during generation could truncate the stream, and the Quest discarded queued audio when the transport closed during playback. The backend now lets the turn finish within the provider’s advertised deadline. The Quest drains already received PCM across a transport rotation. A genuine provider interruption clears the prior reply as before. This identifies a code path that can cut off a reply. The cause of any particular earlier report remains unverified.

The Quest sends microphone PCM16 mono in 40 ms chunks at 16 kHz. Gemini returns 24 kHz PCM16, which the Quest renders incrementally. Voice, camera and WebRTC keep independent data paths. Selected privacy-processed images require consent. Only a current validated raycast measurement can support a numerical visual answer. If the named object lacks an associated measurement, Gemini is instructed to give the separately measured forward-surface distance when available and leave the object’s identity uncertain. [Gemini Live formats and capabilities](https://aistudio.google.com/docs/live-api/capabilities) · [Provider connection lifecycle](https://aistudio.google.com/docs/live-api/session-management)

Real Free-tier provider checks sent authored text. Five consecutive French turns and five consecutive English turns completed in separate persistent sessions, including contextual follow-ups. First audio for those ten turns arrived in 375–703 ms from typed submission. Earlier ambiguous English location/color wording stalled the probe on the second turn. The probe had no camera tool responder, so that result cannot establish a provider outage. Authored output timing excludes microphone capture, end-of-speech delay and the wearer’s audible playback. [English measurements](../evidence/test-results/final-completion-gemini-en-followup-20261130.json) · [French measurements and initial English stall](../evidence/test-results/final-completion-gemini-realtime-20261130.json)

After the laptop rotated to the patched backend, the real headset session completed four provider turns in the sampled window. The last sampled turn took 1.56 s from the backend’s final speech-energy sample to first generated audio. The time is an approximation and excludes Unity and speaker output delays. The old and new sessions asked different questions, so the readings do not establish a latency improvement.

The wearer heard a valid 2.4 m surface reading but reported that Gemini did not identify the visible door. The previous protocol sent the image as a separate real-time video message, so a successful send only established transport. Google documents that real-time modalities are processed as concurrent streams. Current and historical selected images are now attached to the corresponding function response by ID and media reference. A real Gemini Live check read a generated sign correctly and returned 82,561 audio samples in a complete turn. The wearer then reported success on the physical door and surface retest. No tape reference was supplied for that test. [Live protocol reference](https://aistudio.google.com/api-reference/live) · [Sanitized provider result](../evidence/test-results/final-completion-live-tool-image-20261130.json)

## Meta depth

The pinned MRUK 85 passthrough component supplies the left RGB pose and image timestamp. YOLO operates on the full camera extent resized to its tensor dimensions. The code converts normalized top-left box points to Meta’s bottom-left viewport, casts world-space rays from the captured pose, rejects stale or inconsistent results, and reports distance from the camera to the visible surface. Object depth checks the center ray and eight neighboring rays. The generic forward measurement uses five rays near the latest camera center and reports an unlabeled surface only when all five yield a consistent cluster. A rejected reading carries a reason and no numeric estimate. The generic reading uses its own pose timestamp and sample count. It makes no claim about what object produced the hit. [Meta CameraToWorld](https://developers.meta.com/vr/documentation/unity/unity-sample-camera-to-world/) · [Meta environment raycasting](https://developers.meta.com/vr/documentation/unity/unity-mr-utility-kit-environment-raycast/)

The new data is visible on the Quest and in the laptop dashboard Live Vision page. No new Cloudflare dashboard release was published. The project’s 0.2–4.0 m filter is a software acceptance envelope. A tape-measured error range requires physical measurements.

## Release and regression checks

Python passed 225 tests with six skipped. All 36 JavaScript tests and the dashboard production build passed. All 53 C# core checks passed. Unity 6000.3.0f1 compiled and built the normal signed ARM64 player after the scene compatibility issue was corrected. The build uses a separate temporary scene from the pinned upstream sample and preserves the saved scene. The existing APKs were preserved. The replacement was checked for matching permissions, package identifier, signing certificate and known credential strings before the ordinary data-preserving installation. The installed APK matched the local binary by SHA-256. [Release artifact receipt](../evidence/test-results/release-quest-apk.json)

Run the laptop from the repository root.

```powershell
.\scripts\start-worldoutloud-live.ps1 -Port 8004
```

The production account and saved scene remain in place. The new APK uses a one-time native sign-in then stores its rotating refresh grant under Android Keystore. The build contains no plaintext account credential. No headset system setting, OS, firmware, partition or other application changed during verification.

## Acceptance matrix

| Component | Status | Evidence |
| --- | --- | --- |
| Production authentication | OBSERVED-PASS | Native enrollment worked. A later cold launch signed in automatically and opened Gemini Live without another keyboard prompt. Dashboard login, memory and questions returned HTTP 200 with the pinned issuer and authenticated audience. |
| Production backend | OBSERVED-PASS | Updated laptop backend and existing tunnel workflow served the configured production project. Public discovery matched the running instance. |
| Quest camera | OBSERVED-PASS | Tracked physical capture advanced after the update and backend rotation. |
| WebRTC | OBSERVED-PASS | Real Quest video reached both replacement FastAPI processes. Authenticated Chrome decoded 397 frames during the first test and 408 after the attached-image update. |
| Dashboard | OBSERVED-PASS | Browser sign-in and viewer passed. The tunnel dashboard displayed the surface reading and preserved its video element across navigation. |
| YOLO | OBSERVED-PASS | Physical GPU inference count advanced. At least one actual detection carried an accepted environment hit. |
| Meta Depth | OBSERVED-PASS | The Quest measured object and generic surfaces through MRUK. |
| Object distance | NOT-RUN | The Quest gave a 0.395 m estimate without a matched tape reference for that sample. Accuracy awaits repeated tape measures. |
| Generic surfaces | OBSERVED-PASS | A 0.60 m forward surface was published with five contributing rays and zero YOLO objects. |
| Quest overlay | OBSERVED-PASS | Wearer saw the generic surface HUD. Tracking logged one world-anchored object overlay with accepted depth. |
| Gemini Live | OBSERVED-PASS for tested turns | Five generated turns per language passed with authored text. The production headset session exchanged microphone audio and returned generated speech. Ten consecutive physical turns remain NOT-RUN. |
| English | OBSERVED-PASS for provider text and headset reply | Five English provider checks from authored text completed. The wearer reported Gemini’s response to the door question. |
| French | OBSERVED-PASS for provider text | Five native-audio turns from authored text. Physical French dialogue remains NOT-RUN. |
| Audio input | OBSERVED-PASS | Physical Quest sent microphone packets. The backend measured the trigger and response. |
| Audio output | OBSERVED-PASS for audible reply | The wearer reported hearing Gemini’s door response. Completeness and timing to audible output require wearer confirmation. |
| Interruptions | NOT-RUN for controlled physical test | Mock protocol exercised a genuine interruption event. Diagnostics saw one production interruption before rotation, without a controlled wearer confirmation. |
| Reconnection | OBSERVED-PASS | The running Quest switched HTTPS endpoint and resumed real RTP and voice after the first backend rotation. The second rotation included a Quest cold launch and verified automatic sign-in, publishing and a new Live handshake. |
| Supabase cleanup | OBSERVED-PASS | Exactly 200 approved orphan records deleted. |
| Observation links | OBSERVED-PASS | Exactly three live links detached. Original evidence references remain. |
| Questions | OBSERVED-PASS | All 179 original rows preserved. |
| Answers | OBSERVED-PASS | All 179 original answer fields verified unchanged inside the transaction. |
| Observation capacity | OBSERVED-PASS | 200 slots restored immediately. The latest sampled read-only check showed 74 new real images and 126 slots remaining. |
| Final APK | OBSERVED-PASS | Signed ARM64 IL2CPP player built, installed and matched by installed binary read-back. |
| Physical Quest test | Partial | Camera, real detection, measurement production, WebRTC, and audible reply verified. Tape accuracy and extended bilingual voice protocol remain outstanding. |

The core presentation path is ready. The extended depth-calibration and interruption protocol remains open. See the [operator guide](RUN_WORLDOUTLOUD.md) for complete startup and shutdown steps.

During the later dashboard check, the previous Quick Tunnel DNS record had disappeared and the Gemini proof had aged past 24 hours. The running FastAPI process was reused, a replacement tunnel was verified and published through the existing discovery workflow, and the owner-confirmed Gemini receipt was renewed after both authenticated model metadata checks. Both the permanent dashboard and the replacement tunnel returned HTTP 200 for sign-in, status, observations, sessions, history and a real protected stored JPEG. After the Quest resumed capture at approximately 29 FPS, a new browser session at the permanent hostname decoded 220 physical Quest frames with no API errors and preserved video across navigation. Desktop Chrome and a 390-pixel mobile Chrome emulation on the direct tunnel had decoded 408 and 407 physical Quest frames earlier in this cycle. These browser checks performed no production data writes.

[Sanitized production and physical evidence](../evidence/test-results/final-completion-production-20261130.json)
