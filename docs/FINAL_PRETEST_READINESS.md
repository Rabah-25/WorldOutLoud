> Latest verification: [Gemini-only cleanup and final APK status](FINAL_GEMINI_ONLY_APK_STATUS.md). Player build remains blocked; no new final APK. Disposable demo reserve and provider eligibility also block acceptance.

> Current native source also requires a new player build. The cleanup build compiled and passed Editor model/PCM checks, then failed with headless-entitlement404 and unsupported Android build target. All six older APKs remain unchanged and are not claimed to contain this cleanup. See [voice-removal report](VOSK_PIPER_REMOVAL_REPORT.md).

# Current pre-test readiness - Gemini restoration

**NOT READY ? PROVIDER ELIGIBILITY BLOCKER REMAINS.** The earlier local-provider readiness verdict is superseded. The backend/media/memory software remains intact; required Gemini provider acceptance has not run.

Permanent project: `C:\Users\Lenovo\Documents\VrProject\WorldOutLoud`; development branch `feature/final-ai-network-integration`; draft PR5. See [current architecture and evidence](GEMINI_ARCHITECTURE_RESTORATION.md).

```powershell
.\scripts\preflight-worldoutloud.ps1
.\scripts\start-worldoutloud.ps1
```

Full preflight checks existing APK signature/hash/source, local YOLO/OCR/embedding assets, disposable authentication/capacity, network/port and Gemini eligibility. It must report blocked Gemini instead of claiming AI success. Static startup diagnostics allow the backend/dashboard/HTTPS to start for evidence-only debugging while visibly reporting provider BLOCKED. This does not authorize provider calls. Default selected accountB; no production Supabase configuration is copied. The laptop must stay running. HTTPS is signaling transport, not a UDP media relay; hotspot association/direct ICE must still be verified physically.

Normal AI uses Gemini visual reasoning and Gemini Live audio; the local speech fallback is optional and disabled by the canonical launcher. Fresh-frame protection, current/memory isolation, authenticated private resources, announcements, shutdown cleanup and zero-cost guards remain. Ctrl+C stops owned backend and temporary tunnel. Do not reuse expired temporary URLs.

## Verified APK

`quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-Integrated-20261121-230622.apk`

- Package: `org.worldoutloud.quest`; ARM64 IL2CPP.
- SHA-256: `9902c0f744eddc95a7c33ab9af4f4272f5b92e30d3253725c1373ce6ea1af871`.
- Certificate SHA-256: `47c1ab1ee12d0a405951b7bf4771183c199ec14de2f4125ae00a3147f9e88eb5`, matching the preserved original.
- APK source:69766ab. New backend/launcher changes do not alter its authored native inputs. Existing APKs remain intact; none was installed or launched in this pass.

## First physical acceptance - NOT TESTED

1. Verify project Free tier, billing absence, both exact model quotas and matching API key in AI Studio. Complete the local receipt described in the restoration report; do not activate billing. Run the minimal explicit provider tests only after proof is accepted.
2. Run full preflight and startup. Record Gemini provider status separately from HTTPS/auth/backend readiness. Use the same disposable account and current HTTPS origin on Quest and browser.
3. Obtain owner authorization before installation; only a verified org.worldoutloud.quest update may be installed normally with data preserved. No device operation is part of this pass.
4. Local mode A: normal permissions, real camera frames/FPS/orientation, YOLO labels, B stop/restart and fresh results. Online stopped Y sets application URL; X starts original Meta email -> confirm -> password -> confirm flow. Verify !123/ABC behavior physically; no custom keyboard.
5. Native private app configuration must enable Live and disable fallback for primary audio acceptance. Use normal app microphone permission. Test EN/FR, follow-ups, interruption, stop/restart, generated audio audibility and recoverable error statuses. No Gemini key belongs in the APK or app config.
6. View actual moving Quest video in the authenticated dashboard and measure RTP/counters. Test useful-frame storage, session recall and deletion only on consented disposable data. Measure chair/bottle depth against tape; omit unavailable depth. No navigation safety claim.
7. Stop session with B and launcher with Ctrl+C. Record actual measurements. Physical capture/depth/keyboard/audio/hotspot/different-network media remain NOT TESTED here.
