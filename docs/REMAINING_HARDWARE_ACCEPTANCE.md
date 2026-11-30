> Software is ready for the first controlled physical test. Use the new preflight/startup commands and exact checklist in [FINAL_PRETEST_READINESS.md](archive/FINAL_PRETEST_READINESS.md). Every hardware gate below remains NOT TESTED; no installation or launch was performed. Existing signed APK retained because native source is unchanged.

# Remaining acceptance gates

Current integration update: the new signed ARM64 candidate is `Builds/Release/WorldOutLoud-Final-Integrated-20261121-230622.apk`, built from `69766abebcdd7f54aca69e0b764c7cb2c6ce8806`. SHA-256 `9902c0f744eddc95a7c33ab9af4f4272f5b92e30d3253725c1373ce6ea1af871`. Installation remains APPROVAL-PENDING. No ADB commands, installation, launch or headset interaction were performed in this integration task. Read-only device inspection described below belongs to the previous release task. The new simulated PCM Editor contract and actual signed build are software evidence only. See [current functional report](FINAL_FUNCTIONAL_COMPLETION.md).

No user interaction is requested during the autonomous completion run. These are later acceptance tests, not completed demonstrations. Preserve the installed Quest app/data and read `quest/STOCK_DEVICE_POLICY.md` before any later operation. A new APK installation needs the owner's separate approval for this run; none was installed here.

| Gate | Procedure after owner is available | Evidence required / current status |
|---|---|---|
| Quest update | Verify package org.worldoutloud.quest, signing certificate and manifest; explicitly target authorized USB serial; normal data-preserving update only | APPROVAL-PENDING for final Release APK; no system modifications permitted |
| Local capture | Right stick selects local; A starts; consented object/sign, then B stops; repeat | Increasing fresh camera frames/FPS, orientation, responsive controls, no stale image/results after restart. Latest APK NOT-RUN; historical capture is not acceptance of new code |
| GPU detection/depth | Capture consented chair/bottle at measured distances and angles | Actual labels/confidences, inference FPS/latency and native timestamps; invalid/stale ranges absent; compare approximate depth to tape measurements. NOT-RUN |
| Native Quest login | Online stopped: Y sets trusted backend; X initiates native email -> confirm -> password -> confirm -> automatic start; !123/ABC repeatedly | Physical system-keyboard behavior, no premature submission or credential disclosure; no custom keyboard. NOT-RUN for this APK |
| Secure hotspot | Owner-approved laptop sharing; read-only discovery; verified public HTTPS to the isolated disposable backend | Current interfaces/route, stock TLS config200, same user, correct instance; no IP hardcoding. BLOCKED: no physical hotspot; HTTPS DNS/TLS/auth workflow repaired and tested independently |
| Real media | Publish actual Quest/browser camera video, authenticated dashboard Watch live, move camera; stop/restart | Real RTP counters, changing decoded pixels, freshness, connection type/candidate pair, clean shutdown, reconnect. NOT-RUN physical; synthetic encoded path PASS |
| Cross-network | Consenting viewer already on another internet connection | Selected ICE pair + actual moving frames; STUN is not TURN and HTTPS tunnel is not UDP relay. BLOCKED until reachable direct UDP or an authorized free authenticated relay; no paid or anonymous TURN created |
| Voice/languages | Consented microphone EN/FR, interrupt/cancel, switch languages, stop/background | Actual transcription/grounded answer/audio and cleanup, not synthesized roundtrips. NOT-RUN |
| Gemini | Explicit account/model free access verified before enabling provider calls | Legitimate Live setup/audio/tools/recovery and regular fallback; never infer entitlement from source or catalog. BLOCKED |
| Field privacy/accuracy | Consenting faces (profile/occluded/small/poor light), signs and everyday objects | Inspect encoded redaction, false positives/negatives, OCR/object accuracy, helpfulness; no perfect anonymity or clinical claim. NOT-RUN human study |

The permanent Worker dashboard cannot replace FastAPI, aiortc, OCR, YOLO or local speech. Do not change headset settings/certificates/firmware or activate billing to make a gate pass. No firmware, bootloader, partition, Meta application, privileged ADB or settings changes were performed during this task; only explicitly targeted read-only package/model/diagnostic checks and an application APK pull were executed; no installation or launch was performed.

Android phones use only the responsive browser/PWA dashboard: secure account, live Quest viewer, memory/session history, AI, EN/FR and settings. No phone APK is required. Physical browser camera/audio and professor acceptance remain NOT-RUN/pending. See [mobile verification](MOBILE_WEB_VERIFICATION.md).

Read fresh diagnostics with `.venv\Scripts\python.exe -m scripts.collect_quest_diagnostics --help` and its explicit serial/output options. This run found a stale Nov18 diagnostic file; its zero counters are not current camera measurements. Use the final APK report and RELEASE_AND_ROLLBACK.md for the exact approved-update procedure.
