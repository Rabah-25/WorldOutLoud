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

Voice uses Gemini Live exclusively. Earlier engine-specific setup and results are superseded by the current removal audit.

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
