"""A local stop-file lets the actual Windows Python child exit, not just its venv launcher."""

import asyncio
import json
import os
import time
from pathlib import Path

import uvicorn


async def main():
    server = uvicorn.Server(
        uvicorn.Config(
            "backend.app:app",
            host="127.0.0.1",
            port=int(os.environ["WOL_LOCAL_PORT"]),
            access_log=False,
            timeout_graceful_shutdown=10,
        )
    )

    async def shutdown():
        path = Path(os.environ["WOL_LOCAL_STOP_FILE"])
        while not path.exists():
            await asyncio.sleep(0.25)
        server.should_exit = True

    async def metrics():
        from backend.runtime.user_state import states

        last_wall = time.monotonic()
        last_cpu = time.process_time()
        while True:
            await asyncio.sleep(2)
            now = time.monotonic()
            cpu = time.process_time()
            process_cpu = round((cpu - last_cpu) / max(0.001, now - last_wall) * 100, 1)
            last_wall, last_cpu = now, cpu
            rows = []
            for index, state in enumerate(list(states.values())):
                from backend.services.streaming.rtc_stats import transport_evidence

                transports = []
                for peer in list(state.peers):
                    try:
                        transports.append(
                            {
                                "publisher": peer is state.publisher,
                                **await transport_evidence(peer),
                            }
                        )
                    except Exception:
                        transports.append({"error": "RTC_STATS_UNAVAILABLE"})
                rows.append(
                    {
                        "rtc": transports,
                        "owner_slot": index + 1,
                        "stream": state.live is not None,
                        "publisher_state": state.publisher.connectionState
                        if state.publisher
                        else None,
                        "received": state.metrics["received"],
                        "saved_this_process": state.metrics["saved"],
                        "processed": state.metrics["processed"],
                        "dropped_processing": state.metrics.get(
                            "dropped_processing", 0
                        ),
                        "frame_age_ms": round((now - state.last_rtp_received) * 1000, 1)
                        if state.last_rtp_received
                        else None,
                        "processing_ms": state.metrics.get("processing_ms"),
                        "viewer_privacy": state.private_track.metrics
                        if state.private_track
                        else None,
                        "voice": state.voice_metrics,
                    }
                )
            path = Path(os.environ["WOL_LOCAL_METRICS_FILE"])
            with path.open("a", encoding="utf-8") as stream:
                stream.write(
                    json.dumps(
                        {
                            "monotonic": now,
                            "process_cpu_one_core_percent": process_cpu,
                            "owners": rows,
                        }
                    )
                    + "\n"
                )

    watch = asyncio.create_task(shutdown())
    monitor = asyncio.create_task(metrics())
    try:
        await server.serve()
    finally:
        watch.cancel()
        monitor.cancel()
        await asyncio.gather(watch, monitor, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(main())
