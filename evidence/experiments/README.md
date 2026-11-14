# Reproduce experiments

- `python -m scripts.inspect_quest_model`: SHA256 + ONNX validity/shapes; requires onnx 1.18.0 and bootstrap assets.
- `dotnet run --project quest/CoreChecks`: compiled production geometry/freshness/depth math with deterministic assertions.
- `dotnet run --project quest/SourceChecks`: C#9 syntax only; does not resolve Unity APIs.
- `python -m scripts.evaluate_frames`: seeded 320x240 synthetic sharp/duplicate/blur inputs versus save-all.
- `python -m pytest tests/test_webrtc.py`: real encoded synthetic RTP/relay; physical Quest source NOT-RUN.
- `python -m pytest tests/test_quest_live.py`: metadata, disabled-provider behavior, mocked Live handshake/interruption/memory and mocked STT/TTS fallback.
- `python -m pytest tests/test_supabase_repository.py`: owner-scoped Auth/DB/Storage protocol, duplicates, failures, deletion and retry/orphan recovery using contract mocks.
- `python -m scripts.check_supabase_migration`: real PostgreSQL grammar parser; no local database or actual RLS execution.
- `python -m pytest tests/test_supabase_live.py`: genuine authorized cloud tests; opt-ins/credentials required, otherwise SKIPPED/BLOCKED.

Run `python -m scripts.collect_evidence` to capture sanitized logs and wall times.
These experiments are engineering checks, not user feedback or image-understanding accuracy.
