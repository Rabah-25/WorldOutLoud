# Operator and verification scripts

Use the documented commands from the repository root. Script filenames and Python module paths are stable so existing PowerShell launchers, runbooks, and evidence references continue to work.

| Area | Entry points and support modules |
| --- | --- |
| Production runtime | `start-worldoutloud-live.ps1`, `start_live.py`, `serve_local.py`, `https_readiness.py` |
| Development and disposable demo | `start.ps1`, `start-worldoutloud.ps1`, `start-worldoutloud-demo.ps1`, `start_demo.py`, `run-end-to-end-demo.ps1`, `demo-browser.mjs` |
| Configuration and setup | `preflight-worldoutloud.ps1`, `preflight.py`, `check_config.py`, `env_audit.py`, `fetch_local_assets.py`, `fetch_privacy_assets.py`, `renew_gemini_free_receipt.py` |
| Quest build and SDK recovery | `build-quest-release.ps1`, `build_quest_release.py`, `quest_production_config.py`, `inspect_quest_model.py`, `recover_quest_sdk.py`, `range_download.py` |
| Network and device diagnostics | `network_config.py`, `check-demo-network.ps1`, `check-quest-connection.ps1`, `collect_quest_diagnostics.py`, `measure_quest_depth.py`, `observe_production_quest.py` |
| Hardware acceptance | `test-quest-hardware.ps1`, `quest_hil.py`, `quest-hil-dashboard.mjs`, `hil_operate.py`, `hil_live_acceptance.py`, `hil_restore_presentation.py`, `hil_auth_probe.py`, `hil_auth_expiry.py`, `hil_browser_start.py`, `hil_browser_live.mjs`, `hil_visual_acceptance.py`, `summarize_hil_acceptance.py` |
| Local regressions and evidence | `verify-project.ps1`, `collect_evidence.py`, `check_secrets.py`, `check_supabase_migration.py`, `verify_process_rtc.py`, `capture_browser_evidence.py`, `dashboard-runtime-smoke.mjs`, `dashboard-fixtures.mjs`, `dashboard-qa.mjs`, `verify-live-dashboard.mjs`, `verify-viewer-browser.mjs` |
| Experiments | `evaluate_frames.py`, `evaluate_detector.py`, `evaluate_ocr.py`, `evaluate_lowlight.py`, `evaluate_redaction.py`, `evaluate_semantics.py`, `evaluate_pipeline.py` |
| Explicit cloud verification | `run_disposable_checks.py`, `verify_disposable_tunnel.py`, `check_expired_jwt.py`, `verify_existing_cloud.py`, `verify_gemini.py`, `verify_gemini_backend.py`, `verify_gemini_browser.py`, `verify_gemini_live_text.py`, `verify_live_output_budget.py` |
| Deployment and maintenance | `publish-dashboard.py`, `publish_quest_endpoint.py`, `backup-private-config.ps1`, `backfill_embeddings.py`, `audit_dependencies.py` |

For production operation use [the run guide](../docs/RUN_WORLDOUTLOUD.md). Use [disposable cloud testing](../docs/CLOUD_TESTING.md) for authorized test writes. Quest HIL and deployment entry points can perform explicit hardware or cloud actions. Check their linked runbooks and scope before use.
