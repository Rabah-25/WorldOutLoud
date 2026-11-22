> Current integrated demonstration: add `-LocalVision -Account B` only after the pinned assets are verified. Show `integrated-generative-vlm.json` and `integrated-vlm-pipeline.json` for actual local model execution; a fallback/mock is not generation. Current build and test counts are in [FINAL_FUNCTIONAL_COMPLETION.md](FINAL_FUNCTIONAL_COMPLETION.md). The following earlier measurements are dated snapshots, not a controlled comparison.

# Five-minute professor demonstration

1. Explain the data path and limitation: Quest/phone consented raw live video reaches the trusted laptop, which selects useful frames, runs OCR/YOLO, redacts detected faces and stores private observations in Supabase. It is selected-event memory, not a full recording or a mobility-safety device. Cloudflare hosts the account dashboard; the Python media/AI processor still runs on the laptop.
2. Show [the current matrix](PROJECT_COMPLETION_STATUS.md). Distinguish the real Unity Quest build and mobile browser tests, actual disposable cloud/software media execution and remaining hardware gates. Do not say a synthetic source proves camera permissions or physical depth. Existing comparisons and `evidence/PROFESSOR_DEFENSE.md` explain technology choices; no human feedback or ownership history is invented.
3. Without hardware, run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run-end-to-end-demo.ps1` from the permanent root. It starts a real ephemeral FastAPI server, publishes encoded moving generated video plus a licensed fruit sample, uses real local models and disposable Supabase, and launches headless Chrome to sign in/watch/search/ask. Show its JSON report: changing640x360 video, received/saved counters, orange detection, EXIT ROOM204 OCR, French retrieval and EN/FR speech roundtrips. Audio input is Piper-generated, not a person. Gemini is not invoked. Fixture observations queue deletion only after publisher shutdown; no admin sweep.
4. For a later approved physical presentation follow [the hotspot guide](LAPTOP_HOTSPOT_DEMO.md): owner-enabled laptop sharing, verified trusted HTTPS origin for the isolated backend, same disposable user. Quest: right-stick toggles local/online, local A starts, online X starts native login; stopped Y configures origin; B stops; left stick changes EN/FR. Never alter headset security/settings. Check genuine moving frames and freshness before claiming live video; ask Read the sign / Lis le panneau and then a session-memory question. No headset installation is part of the autonomous run.
5. Show evidence, not slogans: CPU/RAM/synthetic FPS, true fixture limits, user isolation, deletion queue and original APK hash. End with [remaining hardware/provider acceptance](REMAINING_HARDWARE_ACCEPTANCE.md). Student1 explains capture/UI/auth/media; student2 explains vision/privacy/memory. Both must explain the whole path. Current implementation and documentation were AI-assisted and require student review.

Troubleshooting: config checker lists missing names only; never project secrets on screen. HTTP409 means no camera for that account,401 means auth, stale frame age means no fresh video, DNS/TLS failures must be repaired with valid public infrastructure. A successful public `/api/config` is not media connectivity. If hardware/HTTPS is blocked, explicitly show the software-only demo/report and retain the blocker. No certificate installation, TLS bypass, paid TURN or fabricated success.

Android demonstration: open the same HTTPS dashboard in the phone browser; optional PWA only, no APK installation. Use Watch live for the Quest feed; browser Start camera remains available if the professor requires phone capture. Explicitly record that approval and physical browser acceptance are outstanding.

Final presentation result sheet: [FINAL_RELEASE_REPORT.md](FINAL_RELEASE_REPORT.md). Lead with the measured 29.8 synthetic FPS, 31.0 ms median software loopback latency and the 2/60 selected-frame comparison, clearly identifying generated inputs. The actual phone touch browser test and public HTTPS signaling passed. Do not describe host/host software media as cross-network Quest success. Show the active answer-provider badge; evidence-only is functional fallback, not Gemini.

Research method: use identical authored input cards for raw/CLAHE OCR, fixed seed42 for selection, fixed public sample hashes and four thresholds for detector class-presence agreement. Report tiny samples and AI-assisted annotation limits; do not present mAP, statistical superiority or physical accuracy. For privacy show 6 frontal/rotated/resized variants and failure handling, while explaining profile/occluded misses remain possible. Student1 explains capture/auth/browser/transport, student2 processing/DB/retention; both explain the full project and AI assistance honestly. The existing PROFESSOR_DEFENSE.md provides questions/answers. No user feedback was fabricated.

## Physical acceptance presentation sequence (not yet executed)

1. Run the verified laptop launcher and read its publisher state.
2. Open its verified disposable HTTPS dashboard and sign in.
3. Connect the approved candidate Quest app to the same origin/user.
4. Start normal consented camera capture; collect fresh counters.
5. Select Watch live and verify changing frames/RTP, not a saved image.
6. Hold consenting chair/bottle objects and record real labels/confidences.
7. Present an authored sign; verify actual OCR.
8. Compare approximate depth with a measured distance; omit invalid values.
9. Inspect a saved face-redacted observation only with consent.
10. Search this session's visual memory.
11. Ask a previous-sign or before-object question.
12. Confirm a supported spoken answer and show its actual provider.
13. Switch EN/FR and repeat a grounded question.
14. Open the same authorized feed/session in the phone browser.
15. Stop the publisher, confirm viewer shutdown, logout and Ctrl+C.

If the network or hardware acceptance gate prevents a step, state it and use the explicitly synthetic software fallback; never play a stored image as live video.
