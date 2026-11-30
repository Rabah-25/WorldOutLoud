# WorldOutLoud technical evidence

Start with the [production acceptance report](../docs/FINAL_PRODUCTION_COMPLETION_20261130.md) and [latest sanitized session data](test-results/final-completion-production-20261130.json). The [test matrix](TEST_MATRIX.csv) preserves the scope and date of individual checks.

| Location | Contents |
| --- | --- |
| [comparisons/](comparisons/) | Technology choices and alternatives |
| [references/](references/) | Primary references and pinned upstream assets |
| [experiments/](experiments/) | Frame selection, OCR, geometry, privacy, and retrieval experiments |
| [performance/](performance/) | Frame and processing measurements with experimental boundaries |
| [dashboard/](dashboard/) and [screenshots/](screenshots/) | Captured desktop/mobile interfaces and release context |
| [hardware/](hardware/) | Headset test procedures and verification limits |
| [logs/](logs/) and [test-results/](test-results/) | Sanitized build, browser, test, and provider results |
| [archive/](archive/) | Superseded experiments, including the [earlier selection snapshot](archive/initial-frame-selection/synthetic-selection.json) |

The [signed player receipt](test-results/release-quest-apk.json) identifies the local APK. [Gemini Live recovery evidence](../docs/GEMINI_LIVE_PERFORMANCE_RECOVERY.md) distinguishes provider and mixer metrics from physical audio. [Cloud test notes](../docs/CLOUD_TESTING.md) document disposable-project storage and owner isolation. See [oral defense preparation](PROFESSOR_DEFENSE.md) for the presentation.

Run `python -m scripts.collect_evidence` from the repository root with the documented local dependencies and pinned assets. The collector runs local checks and writes sanitized outputs. The frame-selection experiment writes to `evidence/performance/synthetic-selection.json`. Preserve historical measurements and record physical results only when they were observed. Private raw logs, images, grants, and signed APKs stay local.
