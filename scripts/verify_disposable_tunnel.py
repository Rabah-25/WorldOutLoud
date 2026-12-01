"""Explicit disposable-only HTTPS and real synthetic WebRTC experiment; not Quest evidence."""

import asyncio
import base64
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
import numpy as np
import websockets
from aiortc import (
    RTCConfiguration,
    RTCIceServer,
    RTCPeerConnection,
    RTCSessionDescription,
    VideoStreamTrack,
)
from av import VideoFrame
from dotenv import dotenv_values


class ConsentedSynthetic(VideoStreamTrack):
    async def recv(self):
        pts, base = await self.next_timestamp()
        image = np.zeros((240, 320, 3), np.uint8)
        image[:, (pts // 3000) % 250 : (pts // 3000) % 250 + 40] = 255
        f = VideoFrame.from_ndarray(image, format="bgr24")
        f.pts = pts
        f.time_base = base
        return f


from backend.services.streaming.rtc_stats import transport_evidence


async def main():
    root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path.cwd()
    p = dotenv_values(root / ".env.disposable")
    url = sys.argv[1]
    start = time.monotonic()
    production = dotenv_values(root / ".env")
    parsed = urlparse(url)
    if not (
        parsed.scheme == "https"
        and (parsed.hostname or "").endswith(".trycloudflare.com")
        and not parsed.username
        and not parsed.query
        and not parsed.fragment
    ):
        raise SystemExit("Verified temporary HTTPS tunnel URL required")
    if not (
        production.get("SUPABASE_URL")
        and p.get("DISPOSABLE_AUTHORIZED") == "true"
        and p.get("SUPABASE_URL") != production.get("SUPABASE_URL")
        and p.get("SUPABASE_URL")
        == "https://" + p.get("SUPABASE_TEST_PROJECT_REF", "") + ".supabase.co"
    ):
        raise SystemExit("Separate authorized disposable project required")
    report = {
        "source": "authored synthetic moving bar; no physical camera",
        "signaling": "public HTTPS tunnel",
        "media": "same-computer RTP; not a separate-network test",
        "separate_network_test": "NOT-RUN",
        "turn_configured": False,
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
    }
    async with httpx.AsyncClient(base_url=url, timeout=30) as api:
        for path in ("/docs", "/redoc", "/openapi.json", "/.env", "/backend/app.py"):
            assert (await api.get(path)).status_code == 404
        for path in ("/api/status", "/api/observations", "/api/questions"):
            assert (await api.get(path)).status_code == 401
        report["anonymous_private_routes_denied"] = True
        report["debug_and_source_routes_absent"] = True
        # Keep automated stream/sign-out tests separate from the human's account A.
        response = await api.post(
            "/api/auth/login",
            json={
                "email": p["SUPABASE_TEST_EMAIL_B"],
                "password": p["SUPABASE_TEST_PASSWORD_B"],
            },
        )
        response.raise_for_status()
        token = response.json()["access_token"]
        api.headers["Authorization"] = "Bearer " + token
        payload = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "==="))
        if payload.get("iss") != p["SUPABASE_URL"] + "/auth/v1":
            raise SystemExit("Unexpected authentication issuer; video test aborted")
        report["disposable_issuer_verified"] = True
        report["tls_verification"] = True
        for path in ("/api/status", "/api/observations", "/api/questions"):
            (await api.get(path)).raise_for_status()
        report["authenticated_private_reads"] = "PASS"
        settings = await api.get("/api/rtc/config")
        settings.raise_for_status()
        ice = RTCConfiguration(
            iceServers=[
                RTCIceServer(**entry) for entry in settings.json()["iceServers"]
            ]
        )
        report["stun_configured"] = bool(ice.iceServers)
        publisher = RTCPeerConnection(ice)
        viewer = RTCPeerConnection(ice)
        frame = asyncio.Future()
        published = None

        @viewer.on("track")
        def receive(track):
            async def read():
                hashes = set()
                dimensions = None
                for _ in range(5):
                    f = await track.recv()
                    dimensions = [f.width, f.height]
                    hashes.add(
                        hashlib.sha256(
                            f.to_ndarray(format="bgr24").tobytes()
                        ).hexdigest()
                    )
                if not frame.done():
                    frame.set_result(
                        {
                            "dimensions": dimensions,
                            "distinct_decoded_frames": len(hashes),
                        }
                    )

            asyncio.create_task(read())

        async def negotiate(pc, role):
            await pc.setLocalDescription(await pc.createOffer())
            r = await api.post(
                "/api/rtc",
                json={
                    "sdp": pc.localDescription.sdp,
                    "type": "offer",
                    "role": role,
                    "platform": "web",
                    "device_name": "Consented synthetic tunnel test",
                },
            )
            r.raise_for_status()
            await pc.setRemoteDescription(
                RTCSessionDescription(sdp=r.json()["sdp"], type=r.json()["type"])
            )
            return r.json()

        try:
            viewer.addTransceiver("video", direction="recvonly")
            publisher.addTrack(ConsentedSynthetic())
            published = await negotiate(publisher, "publish")
            await asyncio.sleep(2)
            await negotiate(viewer, "view")
            decoded = await asyncio.wait_for(frame, 20)
            assert decoded["distinct_decoded_frames"] > 1
            report["viewer_frame_dimensions"] = decoded["dimensions"]
            report["distinct_decoded_frames"] = decoded["distinct_decoded_frames"]
            report["viewer_transport"] = await transport_evidence(viewer)
            assert (
                report["viewer_transport"]["inbound_rtp_packets"] > 0
                and report["viewer_transport"]["selected_pairs"]
            )
            assert any(
                t["dtls_state"] == "connected"
                for t in report["viewer_transport"]["transport"]
            )
            try:
                async with websockets.connect(
                    url.replace("https://", "wss://", 1) + "/api/live", open_timeout=15
                ) as ws:
                    await ws.send(json.dumps({"token": token, "language": "en"}))
                    event = json.loads(await asyncio.wait_for(ws.recv(), 10))
                    assert event.get("error") == "LIVE_DISABLED" and not event.get(
                        "ready"
                    )
                    report["websocket_disabled_fallback"] = (
                        "PASS actual authenticated WSS, no provider call"
                    )
                    await ws.recv()
            except websockets.ConnectionClosed as close:
                report["websocket_policy_close"] = (
                    close.rcvd.code if close.rcvd else None
                )
                assert (
                    report["websocket_policy_close"] == 4403
                )  # This test backend deliberately keeps Gemini Live disabled.
            report["publisher_connection"] = publisher.connectionState
            report["viewer_connection"] = viewer.connectionState
            status = (await api.get("/api/status")).json()
            report["server_received"] = status["metrics"]["received"]
            report["result"] = "PASS"
        except Exception as error:
            report.update(result="FAIL", error=type(error).__name__)
            if isinstance(error, httpx.HTTPStatusError):
                report.update(
                    http_status=error.response.status_code,
                    endpoint=error.request.url.path,
                )
        finally:
            try:
                if published:
                    stopped = await api.delete("/api/rtc/" + published["peer_id"])
                    stopped.raise_for_status()
                    report["authenticated_publisher_stop"] = "PASS"
                    rows = await api.get(
                        "/api/observations",
                        params={"session_id": published["session_id"]},
                    )
                    rows.raise_for_status()
                    for row in rows.json():
                        (
                            await api.delete("/api/observations/" + row["id"])
                        ).raise_for_status()
                    report["fixture_deletion"] = (
                        "Only this generated session queued for normal deletion"
                    )
            except Exception as error:
                report.update(result="FAIL", cleanup_error=type(error).__name__)
            await asyncio.gather(
                publisher.close(), viewer.close(), return_exceptions=True
            )
            try:
                signed_out = await api.post("/api/auth/logout", timeout=10)
                report["logout_http_status"] = signed_out.status_code
                if signed_out.status_code != 200:
                    report["result"] = "FAIL"
            except httpx.RequestError as error:
                report.update(result="FAIL", logout_error=type(error).__name__)
    report["elapsed_seconds"] = round(time.monotonic() - start, 2)
    Path(
        "evidence/test-results/disposable-https-rtc-"
        + datetime.now(timezone.utc).strftime("%Y%m%d")
        + ".json"
    ).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    if report["result"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
