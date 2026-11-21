Current targets: native Quest Unity plus the same laptop/phone browser dashboard; no phone APK. Use MOBILE.md and FINAL_PRESENTATION_DEMO.md for current instructions.

# Demonstration and startup

Use the existing ignored .env. Do not overwrite credentials or enable production
cleanup. For a new checkout, configure .env.example and the authorized Free project
as described in README, then fetch the local vision/speech assets.

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
# Separate terminal:
npm.cmd run dev
```

1. Open http://localhost:5173. Sign in with your own Supabase Auth account.
2. Select EN or FR, consent to camera capture and publish a consenting scene.
   Show a moving card to distinguish live video from a still. A same-user second
   viewer may subscribe; cross-user viewing must be rejected.
3. Present a sharp sign, repeated sign, blurred sign and changed scene. Review the
   timeline and explain sharpness, novelty and interval selection independently of YOLO.
4. Ask ?Read the sign? / ?Lis le panneau?, then explicitly choose past memory to
   search an earlier sign. Inspect actual evidence IDs and timestamps.
5. Ask about an unseen object or safe route; explain uncertainty and safety limits.
6. Select Local Vosk/Piper, consent to microphone and start. Test a bounded EN/FR
   spoken turn and Stop. Actual physical audio on this device is still NOT-RUN;
   do not claim the synthetic speech experiment proves microphone or speaker quality.
7. Stop capture and confirm tracks stop. Do not delete valuable production evidence.
8. Separately show the reproducible synthetic/cloud demonstration:

```powershell
.venv\Scripts\python.exe -m scripts.run_disposable_checks --pipeline
```

This requires the already authorized separate test project and ignored private
configuration. It sends encoded synthetic video through actual local models and
Supabase; it does not use a physical camera or Gemini. Show the JSON/logs truthfully.
Only the dedicated cloud test fixtures may be deleted by the test suite.

No Quest demo is claimed: follow quest/README.md after installing the exact Editor
and Android modules and attaching a Quest. No Android APK was built. The phone
requirement remains unresolved by the professor; the browser/PWA remains available.
Gemini generation is blocked pending confirmed free model access. All generated
answers in the recorded integration run are evidence-only.
