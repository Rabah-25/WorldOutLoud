# Final pre-test readiness - 22 November 2026

**READY FOR PHYSICAL QUEST TESTING**, for a controlled first test using the existing verified Quest APK and the local academic pipeline. This is software acceptance, not physical headset acceptance or a safety certification.

Permanent project: `C:\Users\Lenovo\Documents\VrProject\WorldOutLoud`. Branch: `feature/final-ai-network-integration`. [Draft PR5](https://github.com/Rabah-25/WorldOutLoud/pull/5); no merge or production deployment. The final published commit is available from `git rev-parse HEAD` and the external Git-bundle receipt. Pre-test implementation commit: `777b3673bc4f4413ccb9bf491bc80f903391d4f9`. Earlier integration source was9c481ba; the documentation/evidence commit follows it without changing native APK inputs.

## Two commands

Run from the permanent project root in PowerShell:

```powershell
.\scripts\preflight-worldoutloud.ps1
.\scripts\start-worldoutloud.ps1
```

Preflight runs before startup, with port8002 free. It verifies configuration, asset hashes, APK/package/signer/source correspondence, available memory, network/port prerequisites, actual disposable authentication/capacity, YOLO/OCR/embeddings, synthesized EN/FR Vosk/Piper and actual image-conditioned Qwen inference. It performs no media/database writes or headset operations. A temporary Auth session is created and revoked with local scope; other sessions are not globally revoked. PASS, BLOCKED and NOT TESTED are distinct. Report: `evidence/test-results/pretest-preflight.json`.

The startup command validates prerequisites, starts one owned Qwen runtime, performs an actual image probe using that same runtime, starts isolated FastAPI/static React and a temporary trusted HTTPS tunnel, then prints READY and the exact live URL. It defaults explicitly to disposable accountB; `-Account A` remains available butA is at its application cap. Credentials stay in existing private files. Use the same selected disposable account in Quest and dashboard; production credentials do not belong to this test origin. Do not project private files/passwords during the presentation.

Startup refuses missing engines, invalid ICE configuration, insufficient capacity, occupied port or failed model/backend readiness. It does not kill an existing service to free a port. `-Check` is a bounded startup/TLS/auth smoke test which stops afterward; its printed URL expires and must not be reused. Normal startup keeps its processes alive until Ctrl+C.

Ctrl+C unwinds the application before the model because the CLI executes the owned module in the same Python process (`runpy.run_module`). The backend and tunnel are terminated by their existing ownership handlers. A test injected Python KeyboardInterrupt after actual authenticated READY and verified all3owned processes exited and port8002 closed. This tests the exception Python uses for Ctrl+C; an actual operator keyboard press remains a later acceptance check. Injecting failure into the verified owned backend also produced BACKEND_EXITED_UNEXPECTEDLY and stopped the remaining owned resources. No unrelated application was stopped.

## Workflow audit

| Path | Code / actual evidence |
|---|---|
| Quest capture -> stream | QuestCamera / QuestDetector / QuestStreamer; official pinned APIs and continuous video source; compiled APK, physical execution NOT TESTED in this pass |
| RTP -> selected memory | backend.app / Vision / OnnxDetector / OCR / privacy / SupabaseRepository; real encoded synthetic frames, actual local engines and disposable private Storage/vector writes passed |
| Current question | A fresh active RAM frame is selected after acquiring the inference lock; stopped/stale video cannot borrow recent archived photos. Generated replies say they describe a captured image |
| Memory question | Explicit memory/session/time/semantic retrieval remains Supabase-only and owner scoped; archived evidence still answers historical questions |
| Answer -> speech | Shared bounded Qwen image provider -> Piper PCM; native QuestConversation handles24kHz output, generation invalidation and bounded queues; Vosk16kHz input generated-audio tests passed |
| Optional alerts | Default off; fresh repeated native observations and live RTP required. Both typed questions and speech suppress alerts; cancellation clears the owner-scoped question counter |
| Lifecycle | Existing owner isolation, start/stop/restart, token checks, stale native metadata, language and logout tests retained; real process media pause/resume/republication and cleanup passed |

The demo now preserves configured public STUN. TURN settings must come explicitly from disposable configuration with verified-free confirmation; production TURN credentials are never inherited. The same shared ICE validator serves the backend and preflight, avoiding configuration drift.

## Actual results

- 128 Python regressions passed;5opt-in cloud/cleanup tests skipped in the ordinary suite. 26JavaScript tests,25Quest core checks,11C#syntax files, React production build and credential scan passed. No test/security guard was removed. The old uploaded-photo tests now explicitly request memory instead of implicitly calling a stopped camera current.
- Actual local Qwen generation and EN/FR Vosk -> Qwen -> Piper plus encoded video, private disposable memory and actual Chrome video/AI/history/settings passed. Full run88.93s; typed replies7541.29/9076.53ms; speech10448.19/11168.68ms. Generated audio is not a microphone or audible-speaker test.
- Full-run incoming video29.92FPS;23matching-PTS software latency samples31ms median/62ms p95; Python peak1456.57MiB. These are synthetic same-host measurements, not Quest or physical-network performance.
- Separate160x120pattern experiment with actual generation:2244.17ms model request;28.96incomingFPS and28.52decoded-viewerFPS during inference; latest-frame age32ms. It does not establish640x360viewer or Quest FPS.
- Paired identical204/305sign inputs with empty OCR hints: four-thread median2947.05ms versus eight-thread2668.06ms; model peaks2775.96/2778.60MiB;4samples/configuration. Eight threads improved this small median by about9.5%, insufficient to justify greater contention; default4 retained. Initial Editor setup overlapped part of the experiment, and other desktop workload was not controlled; this is not a statistical speed claim. Abort followed by another real answer recovered within5.33/5.64seconds.
- First preflight's provisional5GiB free-memory threshold rejected a working environment. Real model runs passed with3.70-4.24GiB initially free and model peak about2.72GiB. The check now requires3GiB plus actual engine/model probes; this is a practical guard, not a guarantee of worst-case system RAM. No other applications were closed to obtain a pass.
- Read-only accountB counts after the one necessary full integration session:138observations used/62free;31questions used/469free. Preflight requires60free observations (five minutes at the selector's maximum1save/5seconds) and20questions. Recheck immediately before testing; capacity is not unlimited. No old rows were purged or quota increased. Only new generated test-session fixtures were queued for normal deletion by the integration harness.
- Actual Unity6000.3.0f1 Android batch compile/load check exited0 with no C#compiler errors. The log included nonfatal headless-entitlement warnings, then explicitly exited batch mode successfully. No license reset, sign-out, activation or SDK upgrade was performed. No new player build was necessary because authored Quest inputs still match the signed APK.

Receipts: `pretest-preflight.json`, `pretest-vlm-benchmark.json`, `pretest-interruption.json`, `integrated-vlm-pipeline.json`, `integrated-process-rtc.json` and sanitized `pretest-*` logs in root evidence. Missing Python static type/lint/coverage tooling is NOT CONFIGURED, not a fabricated pass.

## Verified APK

`quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-Integrated-20261121-230622.apk`

- Package: `org.worldoutloud.quest`; ARM64 IL2CPP.
- SHA-256: `9902c0f744eddc95a7c33ab9af4f4272f5b92e30d3253725c1373ce6ea1af871`.
- Certificate SHA-256: `47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5`, matching the preserved original.
- APK source:69766ab. New backend/launcher changes do not alter its authored native inputs. Existing APKs remain intact; none was installed or launched in this pass.

## First physical acceptance checklist - NOT TESTED

1. Obtain separate owner authorization before any update/launch. Follow `quest/STOCK_DEVICE_POLICY.md`; only the verified WorldOutLoud package may be updated normally with data preserved. No OS, firmware, certificate, system-permission or network-setting workaround.
2. Run preflight, then startup; keep the laptop awake/running and use its newly verified HTTPS URL. Use an already configured route between Quest/laptop. Hotspot association and UDP reachability require physical verification; the scripts only inspect adapters. Do not infer them from HTTPS.
3. After authorized application launch, click the right thumbstick to choose local mode; A starts capture. Accept only normal WorldOutLoud camera/scene permission dialogs. Observe fresh frame counts/FPS, correct orientation and actual YOLO labels/confidence. B stops; repeat and verify old results disappear.
4. While stopped, click right thumbstick for online mode. Y configures the new app-specific HTTPS origin. X initiates native email -> confirm -> password -> confirm -> automatic session startup. Verify !123/ABC do not confirm fields. Password must remain masked. Do not send screenshots/logs containing credentials.
5. Sign into the dashboard with the same disposable accountB. Watch live; physically move a consenting object/headset. Verify increasing received counters, actual changing pixels and selected ICE state; a200config response is not camera/media proof. Saved counts may increase slowly because duplicates and poor frames are intentionally rejected.
6. Compare actual chair/bottle labels and approximate depth against tape measurements at several positions. Missing/stale/unaligned depth must remain unavailable; never infer route safety. No source/mock/desktop inference result substitutes for this step.
7. Allow the normal microphone dialog when requested; ask Read the sign / Lis le panneau and a previous-sign/session question. Click left thumbstick to switch EN/FR. Test interruption, stop and restart; check actual speaker audibility and no old playback. Left grip toggles optional announcements only while active; default off.
8. Verify selected private memory, consented face redaction and recall; stop with B, verify viewer shutdown and unknown current-scene answer, then Ctrl+C on the laptop. Capture sanitized app diagnostics and actual timings. No firmware/settings/system application changes.

## Limitations, not hidden software passes

Physical camera, native GPU/depth accuracy, keyboard behavior, microphone/speaker/echo, actual Ctrl+C keypress, hotspot association and cross-network media remain NOT TESTED. The required local academic software path is operational; these are the next acceptance tests.

Model/ASR/OCR outputs are imperfect: the final French visual reply preserved204 but rendered ROOM as R M. Keyword/integration PASS does not establish exact text accuracy or human language quality. Outputs remain model interpretations with captured-image context. Unsupported-object filtering can also reject useful output. Native OpenCV/Vosk calls already running in a worker are not instantly cancellable; Piper has a25second process deadline, while stale responses/playback are discarded. No safety/navigation claim is permitted.

Gemini/Live remains optional and disabled pending legitimately verified-free account/model access. The permanent Worker remains online/read-only and accurately reports no processing backend when the laptop is offline. HTTPS tunnels do not relay WebRTC UDP; different-network viewing requires proven direct reachability or an authorized free authenticated relay. These optional/external items do not block the first controlled same-network Quest test. No permanent processing host, new phone APK, paid dependency or production mutation was introduced.

## Final formatting verification and official references

After adding the uncertainty qualifiers, a separate read-only run of actual Vosk/Qwen/Piper returned `Possible reading: EXIT ROOM 204` and `Lecture possible : EXIT ROOM 204` in5311.88ms and5382.67ms. This used synthesized input and repository contract fixtures, with no actual Supabase/RTP or physical audio. The earlier full pipeline timing remains the earlier run, including its documented French omission. Receipt: `evidence/test-results/pretest-qualified-speech.json`.

The launcher follows Python [runpy.run_module](https://docs.python.org/3/library/runpy.html) in the main thread; it restores argv/environment afterward. Authentication probes explicitly use local session logout because [Supabase sign-out defaults to global scope](https://supabase.com/docs/reference/python/auth-signout).

Graphify local-only refresh produced1578nodes and131communities with no provider calls. Structural extraction remains partial: SQL support is unavailable and the two PowerShell wrappers yield no symbols. The local ignored `graphify-out/graph.html` remains available for navigation; it is not execution or dependency-completeness proof. ECC verification-loop and Ponytail guided the checks and scope; no optional paid plugin was needed.
