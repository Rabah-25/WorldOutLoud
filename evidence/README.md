Latest run: see [current software integration report](../docs/FINAL_OFFLINE_INTEGRATION_REPORT.md), `test-results/offline-*`, `logs/offline-*` and the explicit [hardware gates](../docs/REMAINING_HARDWARE_ACCEPTANCE.md). These supersede older recovery build/count claims without replacing historical evidence. New APK binaries and private logs remain local/ignored.

# WorldOutLoud technical evidence

Evidence is classified as executed local checks, reproducible experiments, or
NOT-RUN/BLOCKED device/provider checks. Never replace missing results with demo data.

| Directory / file | Contents |
|---|---|
| comparisons/ | Technology decisions and realistic alternatives, separated from benchmarks |
| references/ | Official sources and exact upstream/model pins |
| experiments/ | Reproducible model/geometry/frame experiments |
| performance/ | Actual synthetic timings; no headset performance claims |
| screenshots/ | Actual captured UI screenshots with context; no fabricated headset images |
| logs/ | Sanitized command outputs; no credentials/audio/personal frames |
| hardware/ | Required device procedures and BLOCKED status |
| test-results/ | Machine-readable local test summary |
| TEST_MATRIX.csv | Requirement-by-requirement execution state |
| PROFESSOR_DEFENSE.md | Explainable design and oral-defense preparation |

The original master prompt's later evidence-layout text was garbled. This structure
implements the readable requirements explicitly repeated in the continuation; no
unreadable directory names or experimental results were invented.

Run `python -m scripts.collect_evidence` from the activated environment. Model inspection
additionally needs `pip install onnx==1.18.0` and `quest/bootstrap.ps1`. Native logic
checks use .NET 9; syntax checks use .NET 10's local Roslyn assemblies without NuGet.
Unity compilation needs the pinned editor/Android toolchain and remains separate.

Current architecture is Supabase-only. Local provider contract mocks and SQL grammar
checks remain separate from the genuine cloud tests. After explicit approval and
Free-plan verification, a second disposable project passed actual authenticated
vector, hybrid search, two-user RLS/private Storage and retention tests. Production
records/link and the three legacy Q&A were preserved; production cleanup is off.
See [cloud reproduction](../docs/CLOUD_TESTING.md).

New actual results: disposable-semantic-cloud.json, disposable-expired-jwt.json,
disposable-pipeline.json, local-speech-roundtrip.json, detector-public-samples.json
and mobile-isolated-browser.json. The pipeline used encoded synthetic video and
synthesized speech with real local models and cloud persistence. It did not use
physical Quest/Android hardware or Gemini generation. Metadata model listing is
not proof of free Gemini entitlement. Detector labels are provisional AI-assisted
class-presence annotations, not independent human ground truth or box mAP.

Actual EN/FR PNG screenshots are isolated mobile browser renders. All timing
claims include input/hardware boundaries. No headset performance, microphone
accuracy, human feedback or comparative superiority is inferred. Older failed
experiment logs are retained as sanitized history; final logs are clearly named.

See [final report](../docs/FINAL_INTEGRATION.md) for the current completion matrix.

## Native build update ? 2026-11-16

Unity Android compilation and an actual ARM64 IL2CPP APK now passed. The original
Meta scenes passed script validation and the converted model ran on a synthetic
CPU tensor. Physical Quest tests remain NOT-RUN. The dated
[build report](../docs/QUEST_BUILD_20261116.md) and quest-apk-20261116.json supersede
earlier toolchain/APK blockers; they do not establish camera, depth, GPU or audio
runtime success.
