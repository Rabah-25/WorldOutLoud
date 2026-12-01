"""Process-local model ownership and transient per-user media state."""

import asyncio
import os
import time
from collections import deque

from aiortc.contrib.media import MediaRelay
from dotenv import load_dotenv
from fastapi import HTTPException

from backend.services.assistant.alerts import Alerts
from backend.services.quest.context import NativeContext
from backend.services.vision.vision import Vision

load_dotenv()
model_template = Vision()
inference_lock = asyncio.Lock()
states = {}
embedder = None
embedding_error = None
if os.getenv("ENABLE_SEMANTIC_SEARCH") == "true":
    try:
        from backend.services.memory.embeddings import Embedder

        embedder = Embedder(os.environ["EMBEDDING_MODEL_DIR"])
    except Exception:
        embedding_error = "LOCAL_EMBEDDING_MODEL_UNAVAILABLE"


class UserState:
    def __init__(self):
        self.vision = Vision(model=model_template.model, load_model=False)
        self.vision.detector_error = model_template.detector_error
        self.native = NativeContext()
        self.alerts = Alerts()
        self.active_questions = 0
        self.voice_active = False
        self.voice_busy = False
        self.announcements = asyncio.Queue(maxsize=1)
        self.lock = asyncio.Lock()
        self.relay = MediaRelay()
        self.live = None
        self.publisher = None
        self.publisher_session = None
        self.peer_ids = {}
        self.peers, self.tasks = set(), set()
        self.session = None
        self.last_session = None
        self.followup = None
        self.latest_frame = None
        self.latest_received = 0
        self.latest_timestamp = None
        self.last_rtp_pts = None
        self.last_rtp_received = 0
        self.last_activity = time.monotonic()
        self.retry_at = 0
        self.received_times = deque(maxlen=120)
        self.latest_storage = None
        self.storage_count = None
        self.storage_checked = 0
        self.private_track = None
        self.private_relay = MediaRelay()
        self.voice_metrics = {}
        self.capture_telemetry = None
        self.metrics = {
            "selection_checks": 0,
            "processing_errors": 0,
            "processed": 0,
            "processing_skipped": 0,
            "storage_errors": 0,
            "received": 0,
            "saved": 0,
            "duplicates": 0,
            "processing_ms": 0,
            "memory_error": None,
        }


def state_for(user):
    if user.user_id not in states:
        for uid, state in list(states.items()):
            if (
                not state.peers
                and not state.voice_active
                and not state.lock.locked()
                and time.monotonic() - state.last_activity > 300
            ):
                del states[uid]
        if len(states) >= 16:
            raise HTTPException(429, "Transient user capacity reached")
        states[user.user_id] = UserState()
    result = states[user.user_id]
    result.last_activity = time.monotonic()
    return result
