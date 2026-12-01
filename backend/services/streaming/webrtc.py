import asyncio
import hashlib
import logging
import time
from datetime import datetime, timezone
from uuid import uuid4

import cv2
from aiortc import (
    RTCConfiguration,
    RTCIceServer,
    RTCPeerConnection,
    RTCSessionDescription,
)
from fastapi import HTTPException

from backend.repositories.supabase_repository import CloudError
from backend.runtime.user_state import state_for
from backend.services.quest.context import NativeContext
from backend.services.streaming.rtc_config import ice_settings
from backend.services.vision.frame_processing import process_frame
from backend.services.vision.privacy import PrivateVideoTrack
from backend.services.vision.vision import orient_image


async def negotiate(offer, repo, get_auth):
    logging.getLogger("uvicorn.error").info(
        "WOL RTC: authenticated %s offer from %s", offer.role, offer.platform
    )
    state = state_for(repo.principal)
    if len(state.peers) >= 6:
        raise HTTPException(429, "Peer limit")
    if offer.role == "publish" and state.publisher is not None:
        raise HTTPException(409, "Publisher already active")
    if offer.role == "view" and state.live is None:
        raise HTTPException(409, "No live camera for this user")
    pc = RTCPeerConnection(
        RTCConfiguration(
            iceServers=[RTCIceServer(**entry) for entry in ice_settings()["iceServers"]]
        )
    )
    pc.wol_token_hash = hashlib.sha256(repo.principal.token.encode()).hexdigest()
    state.peers.add(pc)
    if offer.role == "publish":
        state.publisher = pc
    session_id = None
    peer_id = str(uuid4())
    state.peer_ids[peer_id] = pc
    closing = False
    pc.cleanup_done = asyncio.Event()
    owned_tasks = set()

    def spawn(coro):
        task = asyncio.create_task(coro)
        owned_tasks.add(task)
        state.tasks.add(task)
        task.add_done_callback(owned_tasks.discard)
        task.add_done_callback(state.tasks.discard)
        return task

    @pc.on("connectionstatechange")
    async def changed():
        nonlocal closing
        if not closing and pc.connectionState in ("failed", "closed", "disconnected"):
            closing = True
            current = asyncio.current_task()
            jobs = [job for job in owned_tasks if job is not current]
            for job in jobs:
                job.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)
            state.peer_ids.pop(peer_id, None)
            if state.publisher is pc:
                state.publisher = None
                state.publisher_session = None
                state.live = None
                if state.private_track is not None:
                    state.private_track.stop()
                    state.private_track = None
                state.latest_frame = None
                state.latest_timestamp = None
                state.native = NativeContext()
                state.alerts.reset()
                viewers = [other for other in state.peers if other is not pc]
                await asyncio.gather(*(other.close() for other in viewers))
                if session_id:
                    try:
                        await repo.end_session(session_id)
                    except CloudError:
                        state.metrics["memory_error"] = "SESSION_END_NOT_CONFIRMED"
            await pc.close()
            state.peers.discard(pc)
            pc.cleanup_done.set()

    @pc.on("track")
    def received(track):
        if offer.role != "publish" or track.kind != "video":
            track.stop()
            return
        logging.getLogger("uvicorn.error").info(
            "WOL RTC: %s video track registered", offer.platform
        )
        state.live = track

        async def consume():
            subscription = state.relay.subscribe(track, buffered=False)
            pending = None
            first = True
            try:
                while True:
                    video_frame = await subscription.recv()
                    if first:
                        logging.getLogger("uvicorn.error").info(
                            "WOL RTP: first %s frame %dx%d",
                            offer.platform,
                            video_frame.width,
                            video_frame.height,
                        )
                        first = False
                    state.metrics["received"] += 1
                    state.last_activity = time.monotonic()
                    state.last_rtp_pts = video_frame.pts
                    state.last_rtp_received = time.monotonic()
                    state.received_times.append(state.last_rtp_received)
                    picture = orient_image(
                        video_frame.to_ndarray(format="bgr24"),
                        offer.rotation,
                        offer.mirrored,
                    )
                    h, w = picture.shape[:2]
                    if max(h, w) > 640:
                        picture = cv2.resize(
                            picture,
                            (round(w * 640 / max(h, w)), round(h * 640 / max(h, w))),
                        )
                    state.latest_frame = picture
                    state.latest_received = state.last_rtp_received
                    state.latest_timestamp = datetime.now(timezone.utc).isoformat()
                    if pending is None or pending.done():
                        pending = spawn(
                            process_frame(
                                picture,
                                repo,
                                state,
                                session_id,
                                capture_info={
                                    "rtp_pts": video_frame.pts,
                                    "time_base": str(video_frame.time_base),
                                    "platform": offer.platform,
                                    "rotation": offer.rotation,
                                    "mirrored": offer.mirrored,
                                },
                            )
                        )
                    else:
                        state.metrics["dropped_processing"] = (
                            state.metrics.get("dropped_processing", 0) + 1
                        )
            except Exception:
                state.metrics["stream_error"] = "VIDEO_TRACK_ENDED"
            finally:
                if state.live is track:
                    state.live = None
                subscription.stop()

        spawn(consume())

    async def watch_auth():
        try:
            deadline = time.monotonic() + 20
            while (
                pc.connectionState not in ("connected", "closed")
                and time.monotonic() < deadline
            ):
                await asyncio.sleep(0.2)
            if pc.connectionState != "connected":
                await asyncio.shield(pc.close())
                return
            while pc.connectionState != "closed":
                await asyncio.sleep(30)
                await get_auth().verify(repo.principal.token, force=True)
        except CloudError:
            await asyncio.shield(pc.close())

    try:
        if offer.role == "publish":
            session_id = await repo.start_session(offer.platform, offer.device_name)
            state.publisher_session = session_id
            state.last_session = session_id
            state.vision.previous = None
            state.native = NativeContext()
            state.alerts.reset()
        await pc.setRemoteDescription(
            RTCSessionDescription(sdp=offer.sdp, type=offer.type)
        )
        if not any(t.kind == "video" for t in pc.getTransceivers()):
            raise ValueError("Video transceiver required")
        if offer.role == "view":
            if state.private_track is None:
                state.private_track = PrivateVideoTrack(
                    state.relay.subscribe(state.live, buffered=False)
                )
            pc.addTrack(
                state.private_relay.subscribe(state.private_track, buffered=False)
            )
        await asyncio.wait_for(pc.setLocalDescription(await pc.createAnswer()), 15)
        spawn(watch_auth())
        return {
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type,
            "peer_id": peer_id,
            "session_id": session_id,
        }
    except Exception as error:
        await pc.close()
        state.peers.discard(pc)
        if state.publisher is pc:
            state.publisher = None
        if isinstance(error, asyncio.TimeoutError):
            raise HTTPException(504, "ICE gathering timed out") from None
        if isinstance(error, ValueError):
            raise HTTPException(422, "Invalid WebRTC video offer") from None
        raise


async def close_peer(peer_id, user):
    state = state_for(user)
    pc = state.peer_ids.get(str(peer_id))
    if pc is None:
        raise HTTPException(404, "Peer not found for this user")
    await pc.close()
    try:
        await asyncio.wait_for(pc.cleanup_done.wait(), 25)
    except asyncio.TimeoutError:
        raise HTTPException(503, "PEER_CLEANUP_NOT_CONFIRMED") from None
    return {"stopped": True}
