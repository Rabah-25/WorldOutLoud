# Verification - 2026-11-14

This is the original browser/backend milestone record. For the later native Quest
source and Gemini Live work, current component status and fresh logs, see
[root evidence report](../evidence/COMPONENT_REPORT.md) and
[test matrix](../evidence/TEST_MATRIX.csv). Original unimplemented-Quest notes below
describe the earlier milestone, not the later source additions.

This is an initial implementation, not completion of the full project specification.

## Executed successfully

- Repository fetched; all six requested branches exist. dev and initial-build
  started at 5223792 with README only. Work stayed on feature/initial-build.
- Python 3.12.16 virtual environment and backend dependencies installed locally.
- `python -m pytest -q -p no:cacheprovider --basetemp=tmp/pytest-full-2`:
  **5 passed in 0.88s**, one dependency deprecation warning.
- Tests cover image metadata/time/text search, retention, image deletion,
  authentication, JPEG ingestion, EN/FR validation, unsupported Arabic rejection,
  evidence-linked uncertainty, blur/duplicate selection and real RTP video relay.
- WebRTC test uses synthetic 320x240 video through actual aiortc encode/SDP/ICE/RTP
  and a receiving peer. It verifies saved observations and received video dimensions.
  It is not a phone, headset or browser camera measurement.
- `npm test`: **1 passed** (client negotiation and failure cleanup).
- `npm run build`: production bundle built successfully with Vite 6.4.6.
- `npm audit`: zero vulnerabilities after updating Vite from the initial vulnerable pin.
- Actual running HTTP server: authorized status 200; unauthorized status 401.
- Chrome inspected EN/FR language switching, labeled inputs and polite/assertive
  status regions; no horizontal overflow in tested phone-width viewport.
- Rendered mobile page viewed. Saving screenshot evidence was rejected by the
  Chrome tool's configured workspace roots; no screenshot artifact is claimed.
- Synthetic selector comparison: 60 inputs, 2 saved versus 60 save-all. Median
  selector 0.2665 ms, p95 0.3977 ms on this computer for seeded 320x240 noise,
  duplicates and blurred copies. See evidence/synthetic-selection.json and
  `python -m scripts.evaluate_frames`. This says nothing about real-world accuracy.

## Limitations and genuine blockers

- No Unity editor, Android SDK or headset found in the inspected standard paths.
  Quest C# component is uncompiled, unbound to a pinned MRUK version and untested.
  Quest local YOLO/depth/voice/WebRTC are not implemented as a working native app.
- No Tesseract installation, local YOLO weights, embedding model, Gemini key/model
  or Supabase credentials configured. Their optional code paths have not been
  exercised with real providers/models. No detection, OCR, semantic quality or
  Gemini accuracy result is claimed.
- No physical Android camera, native APK, browser microphone or speech playback
  test completed. Phone browser workflow requires device testing and secure origin.
- Professor approval for Quest-only delivery is pending; browser versus native
  mobile acceptance also needs confirmation. Phone functionality is retained.
- Cloud archiving is a manual partial path, not full Supabase multimedia memory.
  Cloud Q&A synchronization and object/row retention remain outstanding.
- No participant feedback, actual scene accuracy, physical distance accuracy,
  headset performance or technology benchmark beyond the synthetic selector test.
- One Starlette/AnyIO deprecation warning remains; no test failure is hidden.
- Windows sandbox directory ownership caused failed intermediate pytest runs;
  using a new workspace temp parent resolved them. Those failed runs are not
  represented as passing results.
- GitHub checks are manual-only to avoid automatically consuming potentially
  billable private-repository Actions minutes. Verify free quota before dispatch.

## Required next verification gates

Real phone publisher + second browser viewer; install and evaluate OCR/model
weights; configure only a verified free Gemini project; finish Supabase deletion;
build official Quest samples; validate camera alignment and distance with hardware;
complete native/headset voice; collect consenting bilingual retrieval/answer trials.
