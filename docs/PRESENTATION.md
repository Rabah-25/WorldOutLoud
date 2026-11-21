# WorldOutLoud: eight-slide technical presentation

## 1. The problem and the promise

See through AI. Understand through sound.

A bilingual visual evidence assistant for blind/visually impaired users: describe
objects, read visible text and retrieve earlier observations. A university prototype,
not a navigation/safety system or replacement for mobility assistance.

Speaker: explain the intended phone workflow before introducing the Quest extension.
Never present a headset feature as demonstrated unless it was run on the device.

## 2. One end-to-end architecture

Phone/browser camera -> continuous WebRTC -> Python/OpenCV selection -> local
YOLO/OCR -> private Supabase Storage + PostgreSQL -> evidence retrieval -> short
answer -> speech. Supabase Auth and owner RLS govern memory access.

Quest adds native camera/YOLO/depth source; its Unity/APK/device gate remains open.
There is one React frontend for laptop and phone browser (PWA optional).

## 3. Choosing informative frames

Original-image sharpness rejects blur. A five-second minimum interval limits storage.
Lighting-normalized smoothed pixels and changed patches detect novelty. Eight recent
scenes suppress repeat views. Conditional CLAHE improves dark inputs; selected JPEGs
stay under 150,000 bytes. Selection and streaming run independently.

Speaker: show a repeated card, a changed card, and a blurred card. Explain that
thresholds need field tuning and directional blur is not perfectly classified.

## 4. Genuine local inference

The existing official YOLOv9t ONNX runs through OpenCV-DNN: RGB letterbox, confidence
filter, coordinate conversion and class-aware NMS. Three saved real camera images
produced detections in 95-142 ms each. There is no hand-labeled accuracy score.

Tesseract eng+fra exactly recognized four rendered cards; warm calls were around
58-60 ms. Physical sign accuracy is still pending. Doors/stairs/activity and face
identification are not supported by a claimed tested detector.

## 5. Multimedia memory and meaning

Supabase owns images, objects, OCR, timestamps and questions/answers. Durable cleanup
jobs delete Storage bytes before finalizing metadata. Normal expiry is 24 hours,
with bounded quotas; cloud failures never start a local database.

Optional multilingual MiniLM gives normalized 384D embeddings. On four authored
English descriptions/French queries, real local top-1 retrieval was 4/4; three pairs
had no lexical overlap. This is a tiny controlled set. Cloud vector migration and
owner-isolation validation remain separate acceptance gates.

## 6. Conversation, accessibility and privacy

Large controls, EN/FR, no mobile overflow at390px, camera consent, private sign-in,
source orientation controls and independent preview mirroring. Browser dictation
submits a question; supported browser TTS reads its answer. Vendor speech may leave
the device. Microphone/TTS field execution remains pending.

Gemini/Live source exists, but no model is selected and genuinely verified on the
configured free-only account. An evidence-only answer labels observations and admits
missing evidence; provider failures do not enable paid services.

## 7. Results and demonstration

Show the actual current evidence files rather than invented scores:
- real-cloud-read-inference.json: three matching database/image reads and YOLO times;
- ocr-rendered-cards.json: four actual OCR outputs;
- semantic-local-retrieval.json: cross-language ranking and lexical overlap;
- local-summary.json and logs: automated tests/builds/native source/core checks.

User-reported earlier laptop run: approximately1197 frames and14 saved observations.
Label it user-reported, not a new measured run. Show the live phone/laptop workflow
only with consent and actual credentials. No physical Quest demonstration is claimed.

## 8. Limits, responsibilities and next acceptance tests

Real disposable two-user RLS, vector writes/retrieval, private images and retention
now pass. Still need physical phone browser/audio, real free Gemini eligibility,
Unity Editor/APK and Quest depth/audio/thermal trials.

Student1 leads apps/dashboard; Student2 leads AI/multimedia; both review contracts,
privacy and demonstration. Each must explain their real commits and AI assistance.
Participant feedback is pending; use the consent-aware evaluation protocol.

End with questions. Do not claim an environment or route is safe.

Additional executed evidence: disposable-pipeline.json (actual synthetic RTP, real
cloud save/retrieval and EN/FR speech), disposable-semantic-cloud.json (real RLS),
disposable-expired-jwt.json and mobile EN/FR PNGs. Explain the synthetic/device
boundary and the tiny provisional detector annotations before presenting scores.
