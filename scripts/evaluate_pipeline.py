"""Actual encoded synthetic video -> real cloud memory -> semantic text answer.
Run only via run_disposable_checks.py. This is NOT physical camera/microphone evidence.
"""

import asyncio
import base64
import ctypes
import json
import os
import platform
import secrets
import socket
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np
import uvicorn
from aiortc import (
    RTCConfiguration,
    RTCPeerConnection,
    RTCSessionDescription,
    VideoStreamTrack,
)
from av import VideoFrame
from PIL import Image, ImageDraw, ImageFont

from backend.app import app
from backend.repositories.supabase_repository import Config
from backend.runtime.user_state import embedder, model_template, states


class SignSource(VideoStreamTrack):
    def __init__(self):
        super().__init__()
        image = Image.new(
            "RGB", (640, 360), tuple(220 + secrets.randbelow(36) for _ in range(3))
        )
        sample = Path("models/evaluation/fruits.jpg")
        if sample.is_file():
            image.paste(
                Image.open(sample).convert("RGB").resize((410, 200)), (180, 155)
            )
        ImageDraw.Draw(image).rectangle(
            (570, 300, 620, 345), fill=tuple(secrets.randbelow(200) for _ in range(3))
        )
        ImageDraw.Draw(image).text(
            (40, 35),
            "EXIT ROOM 204",
            font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 48),
            fill="black",
        )
        self.image = np.array(image)[:, :, ::-1].copy()
        self.captured = {}

    async def recv(self):
        pts, base = await self.next_timestamp()
        self.captured[pts] = time.monotonic()
        if len(self.captured) > 512:
            self.captured.pop(next(iter(self.captured)))
        picture = self.image.copy()
        x = (pts // 3000 * 9) % 560
        picture[0:12, x : x + 30] = 0
        frame = VideoFrame.from_ndarray(picture, format="bgr24")
        frame.pts = pts
        frame.time_base = base
        return frame


def memory_mib():
    if os.name != "nt":
        return None
    from ctypes import wintypes as w

    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", w.DWORD),
            ("PageFaultCount", w.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = w.HANDLE
    psapi = ctypes.WinDLL("psapi")
    psapi.GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]
    if psapi.GetProcessMemoryInfo(
        kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb
    ):
        return round(counters.PeakWorkingSetSize / 2**20, 2)
    return None


@asynccontextmanager
async def running_server():
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(16)
    server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning"))
    task = asyncio.create_task(server.serve(sockets=[listener]))
    try:
        for _ in range(200):
            if server.started:
                break
            if task.done():
                await task
            await asyncio.sleep(0.05)
        else:
            raise RuntimeError("Real HTTP server did not start")
        yield "http://127.0.0.1:" + str(listener.getsockname()[1])
    finally:
        server.should_exit = True
        await asyncio.wait_for(task, 20)
        listener.close()


async def main():
    from dotenv import dotenv_values

    prod = dotenv_values(".env").get("SUPABASE_URL")
    from pathlib import Path

    ref = os.getenv("SUPABASE_TEST_PROJECT_REF")
    if (
        not ref
        or ref == Path("supabase/.temp/project-ref").read_text().strip()
        or Config.environment().url != "https://" + ref + ".supabase.co"
        or os.getenv("DISPOSABLE_AUTHORIZED") != "true"
        or Config.environment().url == prod
        or os.getenv("CLEANUP_ENABLED") != "false"
    ):
        raise RuntimeError(
            "Separate authorized disposable project with cleanup disabled required"
        )
    if model_template.model is None or embedder is None:
        raise RuntimeError("Real YOLO and embedding assets required")
    started = time.perf_counter()
    cpu_start = time.process_time()
    expected_provider = "evidence-only"
    output_report = Path("evidence/test-results/offline-software-demo.json")
    report = {
        "status": "RUNNING",
        "kind": "real encoded SYNTHETIC video, actual local models and disposable Supabase; not physical-device evidence",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.system(),
        "python": platform.python_version(),
        "cleanup_enabled": False,
        "cloud_reasoning_invoked": False,
    }
    output_report.write_text(json.dumps(report, indent=2))
    async with running_server() as origin:
        async with httpx.AsyncClient(base_url=origin, timeout=40) as api:
            login = await api.post(
                "/api/auth/login",
                json={
                    "email": os.environ["SUPABASE_TEST_EMAIL_A"],
                    "password": os.environ["SUPABASE_TEST_PASSWORD_A"],
                },
            )
            if login.status_code != 200:
                raise RuntimeError("Real Auth login failed")
            token = login.json()["access_token"]
            api.headers["Authorization"] = "Bearer " + token
            assert (
                await api.get("/api/observations", headers={"Authorization": ""})
            ).status_code == 401
            other = await api.post(
                "/api/auth/login",
                json={
                    "email": os.environ["SUPABASE_TEST_EMAIL_B"],
                    "password": os.environ["SUPABASE_TEST_PASSWORD_B"],
                },
            )
            other.raise_for_status()
            other_token = other.json()["access_token"]
            producer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
            published = None
            viewer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
            seen_frame = asyncio.Future()
            reader_tasks = []

            @viewer.on("track")
            def got_track(track):
                async def receive():
                    while True:
                        frame = await track.recv()
                        if not seen_frame.done():
                            seen_frame.set_result((frame.width, frame.height))

                reader_tasks.append(asyncio.create_task(receive()))

            try:
                source = SignSource()
                producer.addTrack(source)
                await producer.setLocalDescription(await producer.createOffer())
                response = await api.post(
                    "/api/rtc",
                    json={
                        "sdp": producer.localDescription.sdp,
                        "type": "offer",
                        "role": "publish",
                        "platform": "web",
                        "device_name": "Explicit synthetic end-to-end test",
                    },
                )
                if response.status_code != 200:
                    raise RuntimeError("Actual stream negotiation failed")
                published = response.json()
                await producer.setRemoteDescription(
                    RTCSessionDescription(sdp=published["sdp"], type=published["type"])
                )
                viewer.addTransceiver("video", direction="recvonly")
                await viewer.setLocalDescription(await viewer.createOffer())
                view_body = {
                    "sdp": viewer.localDescription.sdp,
                    "type": "offer",
                    "role": "view",
                }
                assert (
                    await api.post(
                        "/api/rtc",
                        json=view_body,
                        headers={"Authorization": "Bearer " + other_token},
                    )
                ).status_code == 409
                answer = await api.post("/api/rtc", json=view_body)
                answer.raise_for_status()
                await viewer.setRemoteDescription(
                    RTCSessionDescription(
                        sdp=answer.json()["sdp"], type=answer.json()["type"]
                    )
                )
                report["viewer_dimensions"] = await asyncio.wait_for(seen_frame, 20)
                report["anonymous_and_cross_user_stream_denial"] = True
                deadline = time.monotonic() + 50
                state = None
                while time.monotonic() < deadline:
                    state = next(iter(states.values()), None)
                    # Continuous analysis need not become idle after a successful durable vector write.
                    if (
                        state
                        and state.metrics["saved"]
                        and state.metrics.get("vector_save_ms", 0) > 0
                    ):
                        break
                    await asyncio.sleep(0.15)
                if (
                    not state
                    or not state.metrics["saved"]
                    or not state.metrics.get("vector_save_ms", 0)
                ):
                    report["failed_save_metrics"] = (
                        dict(state.metrics) if state else None
                    )
                    output_report.write_text(json.dumps(report, indent=2))
                    raise RuntimeError("Real stream processing/save did not complete")
                if state.metrics.get("embedding_error"):
                    raise RuntimeError("Actual selected-frame embedding save failed")
                report["vision_and_save_metrics"] = dict(state.metrics)
                report["local_inference_ms"] = dict(state.vision.timings)
                before = state.metrics["received"]
                sample_start = time.perf_counter()
                latencies = []
                seen = set()
                for _ in range(30):
                    await asyncio.sleep(0.1)
                    pts = state.last_rtp_pts
                    if pts in source.captured and pts not in seen:
                        delay = 1000 * (state.last_rtp_received - source.captured[pts])
                        if delay >= 0:
                            latencies.append(delay)
                            seen.add(pts)
                report["synthetic_received_fps"] = round(
                    (state.metrics["received"] - before)
                    / (time.perf_counter() - sample_start),
                    2,
                )
                report["loopback_rtp_latency"] = {
                    "kind": "same-process synthetic capture-to-received-frame using matching media PTS; not phone or Quest transport",
                    "samples": len(latencies),
                    "median_ms": round(float(np.median(latencies)), 2)
                    if latencies
                    else None,
                    "p95_ms": round(float(np.percentile(latencies, 95)), 2)
                    if latencies
                    else None,
                }
                query_start = time.perf_counter()
                found = await api.get(
                    "/api/observations", params={"q": "sortie salle 204"}
                )
                if found.status_code != 200 or not any(
                    "204" in row["text"] for row in found.json()
                ):
                    raise RuntimeError(
                        "Real cloud semantic retrieval did not recover the OCR card"
                    )
                report["semantic_query_ms"] = round(
                    (time.perf_counter() - query_start) * 1000, 2
                )
                report["retrieved_frame_text"] = "EXIT ROOM 204"
                report["retrieved_by_french_query"] = True
                replies = []
                report["typed_answers"] = replies
                for lang, text in [
                    ("en", "What did the sign say?"),
                    ("fr", "Qu'est-ce qui \u00e9tait \u00e9crit sur le panneau ?"),
                ]:
                    result = await api.post(
                        "/api/ask",
                        json={"question": text, "language": lang, "scope": "auto"},
                    )
                    if (
                        result.status_code != 200
                        or "204" not in result.json()["answer"]
                    ):
                        raise RuntimeError(
                            f"Real sign recall failed ({lang}, HTTP {result.status_code})"
                        )
                    data = result.json()
                    if data["provider"] != expected_provider:
                        report["failed_generation"] = {
                            "stage": "typed",
                            "language": lang,
                            "provider": data["provider"],
                            "provider_error": data.get("provider_error"),
                        }
                        output_report.write_text(json.dumps(report, indent=2))
                        raise RuntimeError(
                            "Expected actual "
                            + expected_provider
                            + " generation; fallback is not a model pass"
                        )
                    replies.append(
                        {
                            "language": lang,
                            "answer": data["answer"],
                            "intent": data["intent"],
                            "scope": data["scope"],
                            "response_ms": data["response_ms"],
                            "provider": data["provider"],
                        }
                    )
                    output_report.write_text(json.dumps(report, indent=2))
                report["typed_answers"] = replies
                history = await api.get("/api/questions")
                if history.status_code != 200 or len(history.json()) < 2:
                    raise RuntimeError("Actual Supabase Q&A history missing")
                report["questions_persisted_in_supabase"] = True
                sid = published["session_id"]
                scoped = await api.get(
                    "/api/observations", params={"session_id": sid, "q": "204"}
                )
                scoped.raise_for_status()
                assert scoped.json() and all(
                    row["session_id"] == sid for row in scoped.json()
                )
                report["session_scoped_recall"] = True
                report["detected_labels"] = sorted(
                    {
                        obj["label"]
                        for row in scoped.json()
                        for obj in row.get("objects", [])
                    }
                )
                if os.getenv("WOL_DEMO_BROWSER") == "true":
                    env = {
                        **os.environ,
                        "WOL_DEMO_URL": origin,
                        "WOL_DEMO_SESSION": sid,
                        "WOL_EXPECTED_PROVIDER": expected_provider,
                    }
                    browser = await asyncio.create_subprocess_exec(
                        "node",
                        "scripts/demo-browser.mjs",
                        env=env,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    try:
                        stdout, stderr = await asyncio.wait_for(
                            browser.communicate(), 90
                        )
                    except asyncio.TimeoutError:
                        browser.terminate()
                        await browser.wait()
                        raise RuntimeError("Browser deadline exceeded") from None
                    if browser.returncode:
                        raise RuntimeError(
                            "Real dashboard demo failed; inspect the local sanitized browser report"
                        )
                    report["browser_dashboard"] = json.loads(stdout.decode())
                else:
                    report["browser_dashboard"] = "NOT-RUN: set WOL_DEMO_BROWSER=true"

            finally:
                try:
                    if published:
                        stopped = await api.delete("/api/rtc/" + published["peer_id"])
                        if stopped.status_code != 404:
                            stopped.raise_for_status()
                        rows = await api.get(
                            "/api/observations",
                            params={"session_id": published["session_id"]},
                        )
                        rows.raise_for_status()
                        for row in rows.json():
                            deleted = await api.delete("/api/observations/" + row["id"])
                            deleted.raise_for_status()
                        report["fixture_cleanup"] = (
                            "Only this session observation IDs queued for durable deletion; Q&A retention unchanged; no administrative sweep"
                        )
                        logout = await api.post("/api/auth/logout")
                        logout.raise_for_status()
                        report["authenticated_logout"] = True
                finally:
                    await asyncio.gather(
                        viewer.close(), producer.close(), return_exceptions=True
                    )
                    for task in reader_tasks:
                        task.cancel()
                    await asyncio.gather(*reader_tasks, return_exceptions=True)

    elapsed = time.perf_counter() - started
    cpu = time.process_time() - cpu_start
    report["wall_seconds"] = round(elapsed, 2)
    report["cpu_seconds"] = round(cpu, 2)
    report["process_cpu_percent_single_core_basis"] = round(100 * cpu / elapsed, 2)
    report["peak_working_set_mib"] = memory_mib()
    report["status"] = "PASS"
    report["limitations"] = [
        "synthetic video is not physical camera capture",
        "Gemini Live audio requires separate legitimate provider tests",
        "no Gemini generation",
        "no physical Quest/Android execution",
        "no human accuracy or feedback study",
    ]
    output_report.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as error:
        target = Path("evidence/test-results/offline-software-demo.json")
        previous = json.loads(target.read_text()) if target.exists() else {}
        previous.update(status="FAIL", error=type(error).__name__)
        target.write_text(json.dumps(previous, indent=2))
        raise
