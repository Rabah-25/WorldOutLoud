# Primary voice: Gemini Live

The default conversation is authenticated Gemini Live audio-to-audio. See [current provider architecture](GEMINI_LIVE_AND_LOCAL_FALLBACK.md). The instructions below concern only the pre-existing opt-in fallback; it is not normal Gemini operation.

# English and French speech

The zero-cost local path is microphone PCM -> Vosk -> evidence/optional regular
Gemini -> Piper -> speaker PCM. It is turn-based speech, not Gemini Live.
The browser records bounded six-second turns, ends after detected silence and
allows Stop to abort capture, requests and playback. A new turn cancels late work.
The native client has analogous cancellation and separate Live connection tasks.
Browser vendor speech is optional and explicitly labeled as potentially external.

Install and fetch the exact free assets from the repository root:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-speech.txt
.venv\Scripts\python.exe -m scripts.fetch_speech_assets
```

Configure the ignored `.env` (retain existing credentials):

```dotenv
ALLOW_LOCAL_SPEECH=true
PIPER_EXECUTABLE=C:/Users/Lenovo/Documents/VrProject/.venv/Scripts/piper.exe
PIPER_MODEL_EN=models/speech/en_US-ryan-low.onnx
PIPER_MODEL_FR=models/speech/fr_FR-siwis-medium.onnx
VOSK_MODEL_EN=models/speech/vosk-model-small-en-us-0.15
VOSK_MODEL_FR=models/speech/vosk-model-small-fr-0.22
```

Use an absolute Piper executable path appropriate to your checkout. Restart the
backend; sign in, select Local Vosk/Piper, consent to the microphone and start.
Microphone access requires localhost or a trusted HTTPS context. Audio worklets
resample mono to 16 kHz PCM16; responses are 24 kHz PCM16. No audio is archived.
Cold model loading can delay the first turn. Browser Stop is required to interrupt
local playback; this fallback does not implement full-duplex acoustic barge-in.

Run `python -m scripts.evaluate_speech` for a local synthesized-voice round trip.
The integrated disposable test is documented in [CLOUD_TESTING.md](CLOUD_TESTING.md).
Actual EN/FR Vosk recognition and Piper synthesis passed on this Windows machine.
These inputs were synthesized, not captured through a physical microphone; audible
speaker output, accents, noise and headset echo remain NOT-RUN.

Gemini Live has protocol, authenticated proxy, context and recovery source code,
but no genuine model handshake or audio conversation has passed. Models.list HTTP
200 establishes advertised model names only. Confirm legitimate free access and
configure an eligible model before enabling any generation; do not assume billing
status from model listing. Regular Gemini is also unverified; evidence-only
responses work without cloud generation. No paid speech service is required.

The fetcher pins hashes and upstream revisions and retains model cards locally.
Vosk uses Apache-2.0; Piper engine uses GPL-3.0. Ryan EN voice is CC BY-NC-SA 4.0
(noncommercial course use; attribution/share-alike applies); Siwis FR is CC BY 4.0.
Attribute the original model authors and review their retained MODEL_CARD files
before distributing weights. They are ignored assets, not repository binaries.
