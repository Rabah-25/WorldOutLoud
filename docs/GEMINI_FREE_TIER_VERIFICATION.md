# Verified Gemini Free tier and real integration - 24 November 2026

## Account and configuration evidence

The owner verified in normal Chrome: project `gen-lang-client-0825900537`, Free tier, no billing attached, and the displayed API-key identifier. The existing private `.env` key matches that masked last-four identifier. Authenticated `Models.get` returned200 for `gemini-3.5-flash-lite` (`generateContent`) and `gemini-3.8-live` (`bidiGenerateContent`). This is owner-observed account evidence plus a local masked comparison and real key access checks, not an independent OAuth key-owner lookup or an automated billing audit. No full key, token, password or key fingerprint is published.

Google rejected automated-browser sign-in. No security bypass, repeated login, profile extraction, account change or billing action was attempted. The normal-browser owner statement was used instead, as explicitly authorized. If independent key ownership proof is needed later, compare the complete existing key locally with the key revealed in the same AI Studio project in normal Chrome, or use Google's official read-only OAuth `keys.lookupKey` under an already authorized account. Never paste the full key in chat/logs or invoke it in shell arguments.

Before editing `.env`, an external CurrentUser DPAPI backup was created and decrypt-equality verified. Only Gemini-specific model/project/receipt/consent fields changed; unrelated credentials and configuration were verified unchanged. `GEMINI_MODEL` had no active reader; its unused disposable override and private declaration were removed. The environment auditor now rejects that obsolete alias. `.env.example` retains safe disabled defaults for new setups.

The private ignored receipt is `tmp/gemini-free-tier.json`: same-key SHA256 binding, selected project, `key_project_verified=true`, explicit owner evidence source, metadata availability evidence, Free/no-billing assertion and actual verification timestamp. It expires after24hours. Reverification must use fresh owner observations; do not simply advance its timestamp. It does not fabricate screenshot evidence or unknown limits. A key alone cannot authorize requests.

| Model | RPM | TPM | RPD | Provider concurrent sessions |
|---|---|---|---|---|
| Gemini3.5Flash-Lite |15|250,000|500|Not applicable to this application path|
| Gemini3.8Live |`unlimited`, as displayed|65,000|`null`: not displayed/unknown|`null`: not established|

`null` does not mean a known unlimited provider quota. Explicit `unlimited` and explicit unknown dimensions are distinct; neither gets a fabricated numeric cap. Known positive limits are enforced, missing/malformed dimension declarations are rejected, and TPM must be a verified positive number. The application independently permits one Live session per backend process, with existing120second/audio/image bounds; this is a local resource policy, not a provider concurrent-session entitlement. The persisted request counter remains usage accounting when RPD is unspecified. Existing one-attempt429/cooldown, consent, key binding, freshness and owner/JWT checks remain. No paid tools or replacement AI services were enabled.

Google's3.8migration changes tool calls to asynchronous by default. The existing serial privacy/memory flow now explicitly declares `behavior: BLOCKING`. Unsupported thinking/affective/proactive-disable settings are absent. Audio remains PCM16 mono16kHz in and24kHz out.

## Real provider results, separate from mocks

A total of3 Vision requests and5 Live sessions were executed, plus2 metadata reads. There was no automated retry loop. Only an authored nonpersonal `EXIT ROOM 204` sign, typed prompts and Gemini-generated test audio were submitted. No physical camera image or human recording was captured.

| Real check | Result |
|---|---|
| Vision reads authored sign, English |PASS;12,824ms|
| Vision reads authored sign, French |PASS;9,861ms|
| Vision supplied-memory-context question |PASS;956ms; context fixture, not Supabase|
| Live English memory + follow-up |PASS;53,280/50,880 generated PCM samples; first/follow-up5,257/3,139ms|
| Live French memory + follow-up |PASS;60,721/49,921 samples;13,636/5,396ms|
| Actual Supabase memory tool |PASS; real owner-authenticated reads and one selected authored image supplied in each language|
| French semantic recall of new English sign |PASS; actual local embedding and Supabase vector search|
| Authenticated FastAPI audio path, English |PASS;35,520 input samples, input transcription,85,440 output samples,18,470ms|
| Authenticated FastAPI audio path, French |PASS;40,481 input samples, input transcription,58,080 output samples,15,948ms|
| Provider interruption |PASS; typed mid-audio interruption produced `interrupted` and21,121 subsequent output samples|

The FastAPI checks used actual `/api/auth/login`, `/api/live`, Supabase JWT verification and Gemini WebSockets on a loopback listener. Input was resampled Gemini-generated test audio, not a microphone. Two new test Q&As were persisted through the existing application path. Provider-generated audio files remain ignored under `tmp/gemini38-live-*-turn*.wav`, available for local listening. No physical speaker audibility or human pronunciation quality is inferred from sample counts. The direct memory probe uses the real repository and production Live setup schema but is not itself the Quest/browser UI. Input/output transcripts prove protocol execution; language-quality assessment is bounded to the authored room-number task.

Receipts: [Live memory](../evidence/test-results/gemini38-live-real.json), [authenticated backend PCM](../evidence/test-results/gemini38-backend-real.json), [interruption](../evidence/test-results/gemini38-interruption-real.json), [account/model metadata](../evidence/test-results/gemini38-account-verification.json). Provider health is process-local: a fresh backend correctly starts `ELIGIBLE_NOT_TESTED` until that process connects; the separate actual test receipts remain evidence of this run.

## Safe disposable demonstration capacity

Production Supabase was never contacted or modified. No old observation was deleted, no database quota changed, no admin purge run, and cleanup remains disabled. One newly authored sign/image/vector and two new Q&As were created in authorized disposable accountB, preserving earlier data. Two generated camera sessions were ended, including an empty session from a corrected probe adapter error; only new test fixtures were touched.

AccountB now has147/200 raw observations (53 remaining) and41/500 questions (459 remaining). A five-minute single-capture demo now explicitly uses at most one selected stored observation per10seconds. The conservative capacity requirement includes the initial/endpoint frame:31 observations and20questions. This fits without deletion. The same shared planner drives preflight and the disposable launcher's real storage interval; tests verify the cooldown and reject intervals below5seconds. General default selection remains5seconds. A longer demo or repeated restarts requires a new capacity check; this is not unlimited storage.

Only persistence pacing changed. Continuous capture, YOLO/depth observations, live WebRTC and transient current-image reasoning remain independent. Stored-frame time resolution is reduced during the bounded demo. Metadata now records the actual selection interval. The other disposable account remains full; the old write-heavy two-owner experiment was not rerun. The read-only test verifies the available accountB image/vector and cross-user denial; accountA has no current unexpired fixture, explicitly marked NOT TESTED. It no longer discards completed owner-isolation checks by skipping the entire test when the second owner has no ready image.

## APK, regression and completion status

The already-built signed `quest/WorldOutLoud/Builds/Release/WorldOutLoud-Final-Gemini-Only.apk` exists and was verified without rebuilding: package `org.worldoutloud.quest`, ARM64 IL2CPP, original signer, matching native source-input hashes. SHA256: `d5de5c48434769412a79b0d93b149d891d86afde3db9ab6c695f584f2f50ade2`. This task changed no native source, built no replacement APK and installed nothing. All seven existing APK hashes remain unchanged. The prior22November build failure is historical; this task verified the successful existing24November build receipt, rather than claiming to have built it itself.

Full regression:162 Python passed/6 opt-in skipped;26 JavaScript passed; React build,25 Quest core checks,11 C# syntax files, dependency consistency and credential scan PASS. Opt-in real read-only Supabase test passed for available fixtures with missing-owner coverage disclosed. Real backend diagnostic startup passed public/private/authenticated status checks and stopped its owned process. Preflight passed environment, accountB capacity, signed APK, actual OCR/YOLO/embeddings and Gemini eligibility. No hardware or public tunnel was opened; existing HTTPS/hotspot prerequisites do not prove media connectivity.

Quota/error handling, owner denial, privacy, cancellation and retry bounds remain regression-tested with mocks; no account was deliberately exhausted to obtain a real429. Actual human microphone recognition, physical Quest speakers, real voice barge-in, headset UI/camera/depth, HTTPS Quest connectivity and cross-network media remain NOT TESTED. There is no new provider eligibility/code blocker in this run. The private owner-evidence receipt must be renewed with fresh verification after24hours. Do not interpret a software preflight PASS as completed hardware acceptance.

## Reproduce

```powershell
# Local tests: never initiates provider calls or installs an APK.
powershell -NoProfile -File scripts/verify-project.ps1
python -m scripts.preflight --account B
# Explicit real-provider tests; require a fresh verified private receipt.
python -m scripts.verify_gemini --run-provider-tests
python -m scripts.verify_gemini_live_text --run-provider-tests --allow-authored-sign
python -m scripts.verify_gemini_backend --run-provider-tests --consent-generated-test-audio
python -m scripts.verify_gemini_live_text --run-provider-tests --allow-authored-sign --interruption-only
```

Use the project's `.venv/Scripts/python.exe` if the Windows Python launcher differs. The memory test creates one necessary authored observation; reruns consume capacity and must pass its headroom guard. Audio-loopback requires its generated WAVs. No provider verifier sends requests without its explicit flags. The normal start command remains `.\scripts\start-worldoutloud.ps1 -Account B`; it uses the independently bounded demo profile and existing HTTPS workflow. No Quest install is authorized by this report.

## Official references

- [Gemini3.8Live model, free pricing and migration](https://aistudio.google.com/docs/models/gemini-3.8-live)
- [Google migration reference](https://github.com/google-gemini/gemini-skills/blob/main/skills/gemini-live-api-dev/references/migration.md)
- [API key owner lookup and required OAuth permission](https://docs.cloud.google.com/api-keys/docs/reference/rest/v2/keys/lookupKey)
- [Gemini rate limits](https://aistudio.google.com/docs/rate-limits), [Free-tier pricing/data use](https://aistudio.google.com/docs/pricing)

Branch `feature/final-ai-network-integration`; draft PR5 remains unmerged. No paid activation, production mutation, secret publication or headset operation occurred.
