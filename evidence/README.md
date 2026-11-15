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

Current architecture is Supabase-only. Auth/database/Storage tests use a labeled
in-memory provider contract mock; genuine cloud RLS and retention tests are skipped
without authorized credentials. The PostgreSQL parser checks grammar only, not live
function execution or policies. See docs/VERIFICATION.md and supabase/README.md.

All execution times are measurements on this computer with synthetic inputs. They
are not detector accuracy, Quest latency, headset battery life or user-study results.

2026-11-15 additions: actual read-only Supabase/image/YOLO experiment, actual local
EN/FR OCR and multilingual semantic retrieval, mobile DOM checks, production
migration dry run, and refreshed local tests/builds. See docs/FINAL_INTEGRATION.md.
Production vector migration was explicitly approved and applied; no real RLS/retention or
headset result is inferred from these additions.
