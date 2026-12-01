import os
import time
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Request

from backend.core.dependencies import repository
from backend.runtime import user_state as runtime
from backend.runtime.user_state import state_for
from backend.services.assistant import gemini_policy
from backend.services.memory.cleanup import cleanup_configured
from backend.services.streaming.rtc_stats import transport_evidence
from backend.services.vision import ocr

router = APIRouter()


@router.get("/api/config")
def configuration(request: Request):
    environment = os.getenv("WORLDOUTLOUD_ENVIRONMENT", "unverified")
    if environment not in ("disposable", "production", "development"):
        environment = "unverified"
    auth = getattr(request.app.state, "auth", None)
    host = urlsplit(auth.config.url).hostname if auth else None
    demo = os.getenv("WOL_DEMO_INSTANCE") if environment == "disposable" else None
    return {
        "supabase_configured": auth is not None,
        "deployment_environment": environment,
        "backend_instance": os.getenv("WOL_BACKEND_INSTANCE") or None,
        "supabase_host": host,
        "supabase_project_ref": host.split(".")[0] if auth else None,
        **({"demo_instance": demo} if demo else {}),
        "read_only": os.getenv("WORLDOUTLOUD_READ_ONLY") == "true",
        "persistent_platform": "Supabase",
        "search_mode": "semantic_with_keyword_fallback"
        if runtime.embedder is not None
        else "postgres_full_text",
        "semantic_search": runtime.embedder is not None,
        "embedding_error": runtime.embedding_error,
        "cleanup_configured": cleanup_configured(),
        "gemini_vision": gemini_policy.eligibility("vision"),
        "gemini_live": gemini_policy.eligibility("live"),
    }


@router.get("/api/status")
async def status(request: Request, repo=Depends(repository)):
    state = state_for(repo.principal)
    if time.monotonic() - state.storage_checked > 10:
        rows = await repo.search(limit=1)
        state.latest_storage = rows[0] if rows else None
        state.storage_count = await repo.storage_summary()
        state.storage_checked = time.monotonic()
    recent = [stamp for stamp in state.received_times if time.monotonic() - stamp < 3]
    transport_fps = (
        (len(recent) - 1) / (recent[-1] - recent[0]) if len(recent) > 1 else 0
    )
    capture = None
    if state.capture_telemetry:
        capture = dict(state.capture_telemetry)
        reported = capture.pop("received_monotonic", None)
        capture["age_ms"] = round((time.monotonic() - reported) * 1000, 1)
        capture["fresh"] = capture["age_ms"] < 5000
    pipeline = {
        "capture": capture,
        "transport": {
            "received": state.metrics["received"],
            "fps": round(transport_fps, 1),
            "dropped_frames": None,
            "drop_metric": "packet loss is reported separately in rtc stats",
            "latest_timestamp": state.latest_timestamp,
            "age_ms": round((time.monotonic() - state.last_rtp_received) * 1000, 1)
            if state.last_rtp_received
            else None,
        },
        "processing": {
            "processed": state.metrics["processed"],
            "skipped": state.metrics["processing_skipped"],
            "selector_checks": state.metrics["selection_checks"],
            "errors": state.metrics["processing_errors"],
            "last_selected_total_ms": state.metrics.get("selected_processing_ms"),
            "timings": state.vision.timings,
            "latency_ms": state.metrics.get("processing_ms"),
        },
        "storage": {
            "saved_this_process": state.metrics["saved"],
            "total_ready": state.storage_count,
            "latest": {key: state.latest_storage[key] for key in ("timestamp", "id")}
            if state.latest_storage
            else None,
            "errors": state.metrics["storage_errors"],
        },
        "voice": {**state.voice_metrics, "active": state.voice_active},
        "viewer_privacy": state.private_track.metrics
        if state.private_track is not None
        else None,
    }
    rtc = []
    for peer in list(state.peers):
        try:
            rtc.append(
                {"publisher": peer is state.publisher, **await transport_evidence(peer)}
            )
        except Exception:
            rtc.append(
                {"publisher": peer is state.publisher, "error": "RTC_STATS_UNAVAILABLE"}
            )
    return {
        "backend_instance": os.getenv("WOL_BACKEND_INSTANCE"),
        "pipeline": pipeline,
        "rtc": rtc,
        "stream": state.live is not None
        and bool(state.last_rtp_received)
        and time.monotonic() - state.last_rtp_received < 3,
        "publisher_state": state.publisher.connectionState
        if state.publisher is not None
        else "none",
        "metrics": state.metrics,
        "session_id": state.publisher_session,
        "frame_age_ms": round((time.monotonic() - state.last_rtp_received) * 1000, 1)
        if state.last_rtp_received
        else None,
        "ocr": ocr.available(),
        "detector": state.vision.model is not None,
        "detector_error": state.vision.detector_error,
        "gemini": gemini_policy.eligibility("vision")["available"],
        "gemini_vision": gemini_policy.eligibility("vision"),
        "gemini_live": gemini_policy.eligibility("live"),
        "storage": "Supabase PostgreSQL + private Storage",
        "search_mode": "semantic_with_keyword_fallback"
        if runtime.embedder is not None
        else "postgres_full_text",
        "cleanup_error": request.app.state.cleanup_error,
        "quest_observation": state.native.current(),
    }
