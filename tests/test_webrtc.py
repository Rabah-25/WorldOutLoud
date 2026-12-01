"""Real encoded loopback RTP; synthetic pixels, not a physical camera trial."""

import asyncio

import httpx
import numpy as np
from aiortc import (
    RTCConfiguration,
    RTCPeerConnection,
    RTCSessionDescription,
    VideoStreamTrack,
)
from av import VideoFrame
from conftest import HEADERS, USER_A

from backend.app import app
from backend.repositories.supabase_repository import Principal
from backend.runtime.user_state import state_for


class SyntheticPattern(VideoStreamTrack):
    def __init__(self):
        super().__init__()
        self.frames = self.skipped = 0

    async def recv(self):
        self.frames += 1
        if self.frames % 5 == 0:
            await (
                self.next_timestamp()
            )  # Source-side dropped frame, not simulated UDP packet loss.
            self.skipped += 1
            await asyncio.sleep(0.04)
        pts, time_base = await self.next_timestamp()
        pixels = np.random.default_rng(pts).integers(0, 255, (240, 320, 3), np.uint8)
        frame = VideoFrame.from_ndarray(pixels, format="bgr24")
        frame.pts, frame.time_base = pts, time_base
        return frame


def test_encoded_video_reaches_server_and_viewer(monkeypatch, cloud):
    monkeypatch.setattr("backend.services.vision.vision.shutil.which", lambda _: None)

    async def scenario():
        async with app.router.lifespan_context(app):
            metrics = state_for(Principal(USER_A, "user-a")).metrics
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app),
                base_url="http://test",
                headers=HEADERS,
            ) as client:
                producer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
                viewer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
                got_frame = asyncio.Future()

                @viewer.on("track")
                def receive(track):
                    async def read():
                        frame = await track.recv()
                        if not got_frame.done():
                            got_frame.set_result((frame.width, frame.height))

                    asyncio.create_task(read())

                async def negotiate(pc, role):
                    await pc.setLocalDescription(await pc.createOffer())
                    response = await client.post(
                        "/api/rtc",
                        json={
                            "sdp": pc.localDescription.sdp,
                            "type": "offer",
                            "role": role,
                        },
                    )
                    assert response.status_code == 200, response.text
                    await pc.setRemoteDescription(
                        RTCSessionDescription(
                            sdp=response.json()["sdp"], type=response.json()["type"]
                        )
                    )
                    return response.json()

                try:
                    impaired = SyntheticPattern()
                    producer.addTrack(impaired)
                    published = await negotiate(producer, "publish")
                    isolated = await client.post(
                        "/api/rtc",
                        headers={"Authorization": "Bearer user-b"},
                        json={"sdp": "not-used", "type": "offer", "role": "view"},
                    )
                    assert (
                        isolated.status_code == 409
                    )  # Another user's live video is not discoverable.
                    for _ in range(100):
                        if metrics["received"]:
                            break
                        await asyncio.sleep(0.1)
                    viewer.addTransceiver("video", direction="recvonly")
                    await negotiate(viewer, "view")
                    assert await asyncio.wait_for(got_frame, 15) == (320, 240)
                    from scripts.verify_disposable_tunnel import transport_evidence

                    transport = await transport_evidence(viewer)
                    assert (
                        transport["inbound_rtp_packets"] > 0
                        and transport["selected_pairs"]
                    )
                    assert metrics["received"] > 0
                    assert metrics["saved"] > 0
                    assert impaired.skipped > 0
                    target = "/api/rtc/" + published["peer_id"]
                    assert (
                        await client.delete(
                            target, headers={"Authorization": "Bearer user-b"}
                        )
                    ).status_code == 404
                    assert (
                        await client.delete(target, headers={"Authorization": ""})
                    ).status_code == 401
                    assert (await client.delete(target)).status_code == 200
                    state = state_for(Principal(USER_A, "user-a"))
                    for _ in range(100):
                        if not state.peer_ids and not state.tasks:
                            break
                        await asyncio.sleep(0.02)
                    assert state.publisher is None and state.live is None
                    assert not state.peer_ids and not state.tasks
                    assert published["session_id"] in cloud.ended_sessions
                    await producer.close()
                    producer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
                    producer.addTrack(SyntheticPattern())
                    previous = metrics["received"]
                    restarted = await negotiate(producer, "publish")
                    assert restarted["session_id"] != published["session_id"]
                    for _ in range(100):
                        if metrics["received"] > previous:
                            break
                        await asyncio.sleep(0.02)
                    assert metrics["received"] > previous
                    assert (
                        await client.delete("/api/rtc/" + restarted["peer_id"])
                    ).status_code == 200

                finally:
                    await producer.close()
                    await viewer.close()

    asyncio.run(scenario())
