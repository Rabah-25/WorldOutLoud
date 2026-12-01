"""Opt-in real authenticated backend PCM loopback with Gemini-generated test audio.
No microphone/device access, production resources, replacement speech model or public listener.
"""

import argparse
import asyncio
import base64
import json
import os
import socket
import subprocess
import sys
import time
import wave
from pathlib import Path

import httpx
import numpy as np
import websockets
from dotenv import dotenv_values

from scripts.check_config import demo_gemini
from scripts.preflight import validate_target


async def exercise(origin, private, audio_dir):
    results = []
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        response = await client.post(
            origin + "/api/auth/login",
            json={
                "email": private["SUPABASE_TEST_EMAIL_B"],
                "password": private["SUPABASE_TEST_PASSWORD_B"],
            },
        )
        response.raise_for_status()
        token = response.json()["access_token"]
        headers = {"Authorization": "Bearer " + token}
        try:
            response = await client.get(origin + "/api/sessions", headers=headers)
            response.raise_for_status()
            sessions = response.json()
            sid = sessions[0]["id"] if sessions else None
            before = await client.get(origin + "/api/questions", headers=headers)
            before.raise_for_status()
            old_ids = {row["id"] for row in before.json()}
            for language in ("en", "fr"):
                with wave.open(
                    str(audio_dir / ("gemini38-live-" + language + "-turn1.wav")), "rb"
                ) as wav:
                    if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                        raise ValueError("TEST_WAV_FORMAT")
                    samples = np.frombuffer(
                        wav.readframes(wav.getnframes()), dtype="<i2"
                    )
                    rate = wav.getframerate()
                # Resampling is signal processing, not another speech model.
                audio = (
                    np.interp(
                        np.arange(round(len(samples) * 16000 / rate)) * rate / 16000,
                        np.arange(len(samples)),
                        samples,
                    )
                    .astype("<i2")
                    .tobytes()
                )
                if not 0 < len(audio) <= 16000 * 2 * 6:
                    raise ValueError("TEST_AUDIO_BUDGET")
                result = {
                    "language": language,
                    "input": "Gemini-generated authored-sign audio resampled to mono PCM16 16kHz; not human microphone",
                    "input_samples": len(audio) // 2,
                    "ready": False,
                    "input_transcription_present": False,
                    "output_samples": 0,
                    "turn_complete": False,
                }
                started = time.perf_counter()
                async with websockets.connect(
                    origin.replace("http://", "ws://") + "/api/live",
                    open_timeout=10,
                    max_size=2000000,
                ) as connection:
                    await connection.send(
                        json.dumps(
                            {
                                "token": token,
                                "language": language,
                                "session_id": sid,
                                "allow_images": False,
                            }
                        )
                    )
                    ready = json.loads(await asyncio.wait_for(connection.recv(), 25))
                    if not ready.get("ready"):
                        raise RuntimeError("BACKEND_LIVE_NOT_READY")
                    result["ready"] = True

                    async def send():
                        data = audio + bytes(16000 * 2 * 2)
                        for offset in range(0, len(data), 640):
                            await connection.send(
                                json.dumps(
                                    {
                                        "audio": base64.b64encode(
                                            data[offset : offset + 640]
                                        ).decode()
                                    }
                                )
                            )
                            await asyncio.sleep(0.02)

                    sending = asyncio.create_task(send())
                    try:
                        async with asyncio.timeout(40):
                            async for raw in connection:
                                event = json.loads(raw)
                                if event.get("error"):
                                    raise RuntimeError("BACKEND_LIVE_FAILED")
                                content = event.get("serverContent", {})
                                result["input_transcription_present"] |= bool(
                                    content.get("inputTranscription", {}).get("text")
                                )
                                for part in content.get("modelTurn", {}).get(
                                    "parts", []
                                ):
                                    data = part.get("inlineData", {})
                                    if data.get("mimeType", "").startswith("audio/pcm"):
                                        result["output_samples"] += (
                                            len(base64.b64decode(data["data"])) // 2
                                        )
                                if (
                                    content.get("turnComplete")
                                    and result["output_samples"]
                                ):
                                    result["turn_complete"] = True
                                    break
                    finally:
                        sending.cancel()
                        await asyncio.gather(sending, return_exceptions=True)
                result["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
                result["status"] = (
                    "PASS"
                    if result["ready"]
                    and result["input_transcription_present"]
                    and result["output_samples"]
                    and result["turn_complete"]
                    else "REVIEW"
                )
                results.append(result)
            after = await client.get(origin + "/api/questions", headers=headers)
            after.raise_for_status()
            new_questions = [row for row in after.json() if row["id"] not in old_ids]
            return {
                "status": "PASS"
                if all(r["status"] == "PASS" for r in results)
                and len(new_questions) >= 2
                else "REVIEW",
                "transport": "actual loopback FastAPI WebSocket + real Supabase JWT + Gemini provider; no mocks",
                "provider_sessions": 2,
                "languages": results,
                "new_test_questions_saved": len(new_questions),
                "microphone_device": "NOT TESTED",
                "physical_quest_speaker": "NOT TESTED",
                "interruption": "NOT TESTED",
                "production_operations": 0,
                "device_operations": 0,
            }
        finally:
            await client.post(origin + "/api/auth/logout", headers=headers)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-provider-tests", action="store_true")
    parser.add_argument("--consent-generated-test-audio", action="store_true")
    args = parser.parse_args()
    if not args.run_provider_tests or not args.consent_generated_test_audio:
        print("NOT RUN: requires explicit provider/audio test flags")
        return 0
    root = Path(__file__).resolve().parents[1]
    private = dotenv_values(root / ".env.disposable")
    production = dotenv_values(root / ".env")
    validate_target(private, production)
    gemini = demo_gemini(root)
    from backend.services.assistant.gemini_policy import eligibility

    for kind in ("vision", "live"):
        if eligibility(kind, gemini).get("error"):
            raise SystemExit("Gemini eligibility blocked")
    env = {
        **os.environ,
        **{key: "" for key in production},
        "PYTHON_DOTENV_DISABLED": "1",
        **gemini,
        "SUPABASE_URL": private["SUPABASE_URL"],
        "SUPABASE_PUBLISHABLE_KEY": private["SUPABASE_PUBLISHABLE_KEY"],
        "SUPABASE_EXPECTED_PROJECT_REF": private["SUPABASE_TEST_PROJECT_REF"],
        "SUPABASE_SECRET_KEY": "",
        "SUPABASE_SERVICE_ROLE_KEY": "",
        "CLEANUP_ENABLED": "false",
        "WORLDOUTLOUD_ENVIRONMENT": "disposable",
        "WORLDOUTLOUD_READ_ONLY": "false",
        "YOLO_MODEL": "",
        "ENABLE_SEMANTIC_SEARCH": "true",
        "EMBEDDING_MODEL_DIR": str(root / production["EMBEDDING_MODEL_DIR"]),
    }
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = "http://127.0.0.1:" + str(port)
    child = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-access-log",
            "--log-level",
            "error",
        ],
        env=env,
        cwd=root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if child.poll() is not None:
                raise RuntimeError("OWNED_BACKEND_EXITED")
            try:
                if (
                    httpx.get(
                        origin + "/api/config", timeout=1, trust_env=False
                    ).status_code
                    == 200
                ):
                    break
            except httpx.RequestError:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("OWNED_BACKEND_START_TIMEOUT")
        report = asyncio.run(exercise(origin, private, root / "tmp"))
    except Exception as error:
        report = {
            "status": "FAIL",
            "error": type(error).__name__,
            "production_operations": 0,
            "device_operations": 0,
        }
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=15)
    report["owned_backend_stopped"] = child.poll() is not None
    (root / "evidence/test-results/gemini38-backend-real.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
