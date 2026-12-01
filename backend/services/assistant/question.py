import asyncio
import re
import time
from datetime import datetime, timezone

import cv2

from backend.repositories.supabase_repository import CloudError
from backend.runtime import user_state as runtime
from backend.runtime.user_state import state_for
from backend.services.assistant.answers import (
    LABELS_FR,
    evidence_answer,
    intent,
    memory_window,
    normalized,
    observations_before,
    requested_label,
)
from backend.services.memory.retrieval import retrieve
from backend.services.vision.privacy import protected_jpeg


async def answer_question(body, repo):
    started = time.perf_counter()
    scope, kind = intent(body.question, body.scope)
    if body.session_id and body.scope == "auto":
        scope = "memory"
    state = state_for(repo.principal)
    session_id = (
        body.session_id
        or state.publisher_session
        or state.session
        or state.last_session
    )
    resolved_question = body.question
    term = requested_label(body.question, LABELS_FR)
    if (
        not term
        and state.followup
        and state.followup[0] == str(session_id)
        and re.search(r"\b(it|that object|lui|cet objet)\b", body.question.casefold())
    ):
        term = state.followup[1]
        resolved_question += " (" + term + ")"
    if (
        kind != "unsupported"
        and term
        and re.search(r"\b(before|avant)\b", normalized(body.question))
    ):
        scope, kind = "memory", "chronology"
    since, until = memory_window(body.question, datetime.now(timezone.utc))
    if kind == "chronology":
        evidence = (
            observations_before(
                await repo.session_evidence(session_id, since, until, limit=50), term
            )
            if session_id
            else []
        )
    elif scope == "current":
        evidence = []
    elif scope == "memory" and session_id:
        evidence = await repo.session_evidence(
            session_id, since, until, term or "", limit=30 if kind == "read" else 3
        )
        if kind == "read":
            evidence = [row for row in evidence if row.get("text", "").strip()][:3]
    elif scope == "memory" and (since or "session" in body.question.lower()):
        evidence = []
    else:
        evidence = await retrieve(
            repo, body.question if scope == "memory" else "", limit=3
        )
    if scope == "current":
        evidence = []  # Archived observations belong to memory, never a stopped/current camera.
    current = state.native.current() if scope == "current" else None
    current_frame_timestamp = None
    if (
        scope == "current"
        and kind not in ("distance", "safety", "unsupported", "chronology")
        and state.live is not None
        and state.latest_frame is not None
        and time.monotonic() - state.latest_received < 2
    ):
        # New frames need not be stored merely because a scene remains unchanged.
        # Current questions can inspect a fresh RAM frame; historical search stays cloud-only.
        async with runtime.inference_lock:
            if (
                state.live is not None
                and state.latest_frame is not None
                and time.monotonic() - state.latest_received < 2
            ):
                picture = state.latest_frame
                captured = state.latest_timestamp
                fresh = await asyncio.to_thread(state.vision.describe, picture)
            else:
                fresh = None
        if fresh:
            jpeg, text, objects, sharpness = fresh
            evidence = [
                {
                    "id": None,
                    "timestamp": captured,
                    "text": text,
                    "objects": objects,
                    "info": "Fresh transient camera frame; not archived",
                    "processing": {
                        "width": picture.shape[1],
                        "height": picture.shape[0],
                    },
                    "_jpeg": jpeg,
                }
            ]
            current_frame_timestamp = captured
    answer = evidence_answer(
        resolved_question, body.language, scope, kind, evidence, current
    )
    provider = "evidence-only"
    provider_error = None
    from backend.services.assistant.reasoning import cloud_configured, generate

    try:
        use_cloud = body.allow_cloud_images and cloud_configured()
        configured = use_cloud
        if body.allow_cloud_images and not configured:
            from backend.services.assistant.gemini_policy import eligibility

            provider_error = eligibility("vision").get("error")
        if (
            kind not in ("distance", "safety", "unsupported", "chronology", "position")
            and evidence
            and configured
        ):
            images = []
            for item in evidence[:1]:
                try:
                    jpeg = (
                        item["_jpeg"]
                        if "_jpeg" in item
                        else await asyncio.to_thread(
                            protected_jpeg, await repo.image(item["id"])
                        )
                    )
                except (ValueError, cv2.error):
                    raise CloudError("PRIVACY_PROCESSING_FAILED") from None
                images.append(jpeg)
            generated, provider, provider_error = await generate(
                repo.client,
                resolved_question,
                body.language,
                evidence[:3],
                images,
                current,
                allow_cloud=body.allow_cloud_images,
                owner=repo.principal.user_id,
            )
            if generated:
                answer = generated
    except CloudError as error:
        provider_error = error.code
    if provider != "evidence-only" and any(
        word in answer.casefold()
        for word in (
            "safe",
            "sans danger",
            "sécurisé",
            "sûr de traverser",
            "path is clear",
            "clear path",
            "no obstacles",
            "no hazards",
            "passage libre",
            "voie est libre",
            "aucun danger",
        )
    ):
        answer = evidence_answer(
            resolved_question, body.language, scope, kind, evidence, current
        )
        provider_error = "UNSUPPORTED_SAFETY_CLAIM"
        provider = "evidence-only"
    ids = [e["id"] for e in evidence if e["id"] is not None]
    if kind == "read" and provider == "gemini":
        answer = re.sub(
            r"^(?:Recognized text|Texte reconnu)\s*:\s*",
            "",
            answer,
            flags=re.IGNORECASE,
        )
        answer = (
            "Lecture possible : " if body.language == "fr" else "Possible reading: "
        ) + answer
    if current_frame_timestamp and provider == "gemini":
        answer = (
            "Depuis l'image capturée : "
            if body.language == "fr"
            else "From the captured image: "
        ) + answer
    history_saved = True
    history_error = None
    try:
        await repo.question(body.question, answer, body.language, ids, provider)
    except CloudError as error:
        if error.code not in (
            "SUPABASE_QUOTA",
            "SUPABASE_RATE_LIMIT",
            "SUPABASE_CONNECTION_FAILED",
            "SUPABASE_OPERATION_FAILED",
        ):
            raise
        history_saved = False
        history_error = error.code
    if term:
        state.followup = (str(session_id), term)
    return {
        "answer": answer,
        "evidence": ids,
        "provider": provider,
        "history_saved": history_saved,
        "history_error": history_error,
        "provider_error": provider_error,
        "supporting_observations": [
            {"id": e["id"], "timestamp": e["timestamp"]}
            for e in evidence
            if e["id"] is not None
        ],
        "current_frame_timestamp": current_frame_timestamp,
        "scope": scope,
        "intent": kind,
        "interpretation": provider == "gemini",
        "response_ms": round((time.perf_counter() - started) * 1000, 2),
    }
