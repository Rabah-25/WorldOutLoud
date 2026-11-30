# Reproducible evaluation

Executed results are in root evidence/test-results and FINAL_INTEGRATION.md.
They distinguish synthetic inputs, authored fixtures, public images, actual cloud
execution and untested hardware. No human feedback has been invented.

## Executed experiments

Voice uses Gemini Live exclusively. Earlier engine-specific setup and results are superseded by the current removal audit.

The four-pair local semantic test and authored real-cloud fixtures establish working
cross-language machinery. They do not establish general search relevance or answer
accuracy. Provider metadata listing does not establish Gemini reasoning performance.

## Required larger study

Capture a held-out consenting phone/Quest sequence with sharp, dark, blurred and
moving scenes. Compare save-all/current gate, enhancement on/off and feasible
pretrained alternatives on the SAME inputs. Record model hashes, CPU/GPU, resolution,
FPS, saved count, rejection reasons, storage bytes, median/p95 and failure cases.

Manually label at least 20 English and 20 French retrieval questions with relevant
IDs, paraphrases, translations, absent evidence and time bounds. Compare keyword,
semantic and hybrid ranking with precision/recall@3, MRR and latency. Keep threshold
selection separate from the held-out set. Score answers for factual support,
uncertainty, language and prohibited safety claims. A successful HTTP response is
not proof of factual accuracy.

Measure physical glass-to-glass latency with a visible clock, reconnects, packet
loss, ten-minute resource/battery/thermal behavior and depth error against measured
ranges/surfaces. Invalid depth counts as a failure, never zero distance. Test local
speech with real EN/FR microphone input, accents, noise, speaker echo and Stop.

Run keyboard/screen-reader/large-text and consenting-user tasks. Record anonymized
feedback only with permission. Those trials and comparisons remain NOT-RUN.

Final paired low-light experiment: `.venv\Scripts\python.exe -m scripts.evaluate_lowlight`; final measurements and limits in evidence/test-results/release-lowlight-ocr.json and FINAL_RELEASE_REPORT.md. Both raw/enhanced inputs scored4/4; no demonstrated accuracy gain. `scripts.audit_dependencies` records the separate security advisory audit, not a quality benchmark.
