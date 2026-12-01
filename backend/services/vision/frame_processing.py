import asyncio
import time
from datetime import datetime, timezone

import cv2
from fastapi import HTTPException

from backend.repositories.supabase_repository import CloudError
from backend.runtime import user_state as runtime
from backend.services.vision.privacy import POLICY


async def process_frame(
    picture, repo, state, session_id, strict=False, capture_info=None
):
    height, width = picture.shape[:2]
    if max(height, width) > 640:
        picture = cv2.resize(
            picture,
            (
                round(width * 640 / max(height, width)),
                round(height * 640 / max(height, width)),
            ),
        )
    received_at = datetime.now(timezone.utc).isoformat()
    if not capture_info:
        state.latest_frame = picture
        state.latest_received = time.monotonic()
        state.latest_timestamp = received_at
    if time.monotonic() < state.retry_at:
        if strict:
            raise CloudError("MEMORY_RETRY_LATER")
        return
    if state.lock.locked() or runtime.inference_lock.locked():
        state.metrics["processing_skipped"] += 1
        return
    async with state.lock:
        start = time.monotonic()
        state.metrics["selection_checks"] += 1
        try:
            async with runtime.inference_lock:
                result = await asyncio.to_thread(state.vision.process, picture)
            if result:
                state.metrics["processed"] += 1
                jpeg, text, objects, sharpness = result
                native = state.native.current()
                save_start = time.perf_counter()
                saved = await repo.save(
                    jpeg,
                    text,
                    objects,
                    sharpness,
                    session_id,
                    {
                        "width": picture.shape[1],
                        "height": picture.shape[0],
                        "box_space": "image_pixels",
                        "privacy_policy": POLICY,
                        "selector": "lighting_normalized_recent_patches",
                        "selection_interval_seconds": state.vision.selection_interval,
                        "timings": state.vision.timings,
                        "native_context": native,
                        "native_association": "concurrent_not_frame_aligned"
                        if native
                        else None,
                        "time_source": "server_receive_utc",
                        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
                        "capture": capture_info or {},
                    },
                    captured_at=received_at,
                )
                state.storage_checked = 0
                state.metrics["save_ms"] = round(
                    (time.perf_counter() - save_start) * 1000, 2
                )
                if saved["saved"]:
                    state.metrics["saved"] += 1
                    state.metrics["upload_ms"] = saved.get("upload_ms")
                    if runtime.embedder is not None:
                        try:
                            description = (
                                text + " " + ", ".join(o["label"] for o in objects)
                            )
                            if description.strip():
                                embedding_start = time.perf_counter()
                                vector = await asyncio.to_thread(
                                    runtime.embedder.encode, description
                                )
                                state.metrics["embedding_ms"] = round(
                                    (time.perf_counter() - embedding_start) * 1000, 2
                                )
                                vector_start = time.perf_counter()
                                await repo.embed_observation(
                                    saved["id"], vector, runtime.embedder.model_id
                                )
                                state.metrics["vector_save_ms"] = round(
                                    (time.perf_counter() - vector_start) * 1000, 2
                                )
                            state.metrics["embedding_error"] = None
                        except Exception:
                            state.metrics["embedding_error"] = "EMBEDDING_SAVE_FAILED"
                            # The confirmed image remains saved; vectors can be backfilled.

                else:
                    state.metrics["duplicates"] += 1
                    if saved["status"] != "ready":
                        raise CloudError("UPLOAD_PENDING_CLEANUP")
            state.metrics["memory_error"] = None
        except CloudError as error:
            state.metrics["storage_errors"] += 1
            state.metrics["memory_error"] = error.code
            state.vision.previous = None
            state.retry_at = time.monotonic() + 30
            if strict:
                raise
        except Exception:
            state.metrics["processing_errors"] += 1
            state.metrics["memory_error"] = "FRAME_PROCESSING_FAILED"
            if strict:
                raise HTTPException(503, "FRAME_PROCESSING_FAILED")
        finally:
            state.metrics["processing_ms"] = round((time.monotonic() - start) * 1000, 1)
            if "result" in locals() and result:
                state.metrics["selected_processing_ms"] = state.metrics["processing_ms"]
