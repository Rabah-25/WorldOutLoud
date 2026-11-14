"""Real encoded loopback RTP; synthetic pixels, not a physical camera trial."""
import asyncio
import os
import tempfile

os.environ.setdefault('APP_TOKEN', 'test-secret-with-at-least-24-characters')
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())

import httpx
import numpy as np
from av import VideoFrame
from aiortc import RTCPeerConnection, RTCConfiguration, RTCSessionDescription, VideoStreamTrack
from backend.app import app, metrics


class SyntheticPattern(VideoStreamTrack):
    async def recv(self):
        pts, time_base = await self.next_timestamp()
        pixels = np.random.default_rng(pts).integers(0, 255, (240, 320, 3), np.uint8)
        frame = VideoFrame.from_ndarray(pixels, format='bgr24')
        frame.pts, frame.time_base = pts, time_base
        return frame


def test_encoded_video_reaches_server_and_viewer(monkeypatch):
    monkeypatch.setattr('backend.vision.shutil.which', lambda _: None)
    async def scenario():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url='http://test',
                                         headers={'Authorization':'Bearer '+os.environ['APP_TOKEN']}) as client:
                producer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
                viewer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
                got_frame = asyncio.Future()
                @viewer.on('track')
                def receive(track):
                    async def read():
                        frame = await track.recv()
                        if not got_frame.done():
                            got_frame.set_result((frame.width, frame.height))
                    asyncio.create_task(read())
                async def negotiate(pc, role):
                    await pc.setLocalDescription(await pc.createOffer())
                    response = await client.post('/api/rtc', json={'sdp':pc.localDescription.sdp,'type':'offer','role':role})
                    assert response.status_code == 200, response.text
                    await pc.setRemoteDescription(RTCSessionDescription(**response.json()))
                try:
                    producer.addTrack(SyntheticPattern())
                    await negotiate(producer, 'publish')
                    for _ in range(100):
                        if metrics['received']:
                            break
                        await asyncio.sleep(.1)
                    viewer.addTransceiver('video', direction='recvonly')
                    await negotiate(viewer, 'view')
                    assert await asyncio.wait_for(got_frame, 15) == (320, 240)
                    assert metrics['received'] > 0
                    assert metrics['saved'] > 0
                finally:
                    await producer.close()
                    await viewer.close()
    asyncio.run(scenario())
