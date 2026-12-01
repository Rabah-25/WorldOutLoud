"""Explicit provider smoke test; no requests before verified zero-cost account proof.
Default is status-only. --run-provider-tests requires recorded account eligibility.
Live test input is an explicitly supplied mono16kHz PCM16 WAV per language.
"""

import argparse
import asyncio
import base64
import json
import os
import time
import wave
from pathlib import Path

import httpx
import websockets

from backend.repositories.supabase_repository import CloudError
from backend.services.assistant import gemini_policy as policy

from .check_config import demo_gemini


async def live_probe(language, wav):
    from backend.services.assistant.live import setup

    with wave.open(str(wav), "rb") as source:
        if (source.getframerate(), source.getnchannels(), source.getsampwidth()) != (
            16000,
            1,
            2,
        ):
            raise RuntimeError("LIVE_TEST_WAV_MUST_BE_16KHZ_MONO_PCM16")
        audio = source.readframes(96000)
    if not audio:
        raise RuntimeError("LIVE_TEST_AUDIO_EMPTY")
    selected = policy.reserve("live", 16000)
    samples = 0
    interrupted = False
    transcript = ""
    started = time.perf_counter()
    url = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
    async with websockets.connect(
        url,
        additional_headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        open_timeout=15,
        max_size=2000000,
    ) as provider:
        await provider.send(json.dumps(setup(selected, language)))
        first = json.loads(await asyncio.wait_for(provider.recv(), 20))
        if "setupComplete" not in first:
            raise RuntimeError("GEMINI_LIVE_SETUP_REJECTED")
        policy.success(selected)

        async def send():
            for offset in range(0, len(audio), 640):
                await provider.send(
                    json.dumps(
                        {
                            "realtimeInput": {
                                "audio": {
                                    "mimeType": "audio/pcm;rate=16000",
                                    "data": base64.b64encode(
                                        audio[offset : offset + 640]
                                    ).decode(),
                                }
                            }
                        }
                    )
                )
                await asyncio.sleep(0.02)
            await provider.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))

        sending = asyncio.create_task(send())
        try:
            async with asyncio.timeout(35):
                async for raw in provider:
                    event = json.loads(raw)
                    if "error" in event:
                        if event["error"].get("code") == 429:
                            policy.quota("live")
                        raise RuntimeError("GEMINI_LIVE_PROVIDER_ERROR")
                    content = event.get("serverContent", {})
                    interrupted |= content.get("interrupted", False)
                    transcript += content.get("outputTranscription", {}).get("text", "")
                    for part in content.get("modelTurn", {}).get("parts", []):
                        data = part.get("inlineData", {})
                        if data.get("mimeType", "").startswith("audio/pcm"):
                            samples += len(base64.b64decode(data["data"])) // 2
                    if content.get("turnComplete") and samples:
                        break
        finally:
            sending.cancel()
            await asyncio.gather(sending, return_exceptions=True)
    return {
        "language": language,
        "status": "PASS" if samples else "FAIL",
        "generated_audio_samples": samples,
        "output_transcription_present": bool(transcript),
        "response_ms": round((time.perf_counter() - started) * 1000, 2),
        "interruption": "observed" if interrupted else "NOT TESTED",
        "physical_audio": "NOT TESTED",
        "resource_cleanup": "connection closed",
    }


async def run(args):
    report = {
        "vision": policy.eligibility("vision"),
        "live": policy.eligibility("live"),
        "real_tests": [],
        "provider_requests": 0,
        "physical_quest": "NOT TESTED",
    }
    if not args.run_provider_tests:
        return report
    # All required account checks happen before any provider connection.
    policy.require("vision")
    policy.require("live")
    import io

    from PIL import Image, ImageDraw, ImageFont

    from backend.services.assistant.reasoning import generate
    from backend.services.vision.privacy import protected_jpeg

    image = Image.new("RGB", (640, 160), "white")
    ImageDraw.Draw(image).text(
        (20, 40),
        "EXIT ROOM 204",
        font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 44),
        fill="black",
    )
    encoded = io.BytesIO()
    image.save(encoded, format="JPEG")
    jpeg = protected_jpeg(encoded.getvalue())
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        for language, question, context in [
            ("en", "Read the sign", {"text": ""}),
            ("fr", "Lis le panneau", {"text": ""}),
            (
                "en",
                "What was written on the earlier sign?",
                {"text": "EXIT ROOM 204", "timestamp": "2026-11-22T09:00:00Z"},
            ),
        ]:
            started = time.perf_counter()
            answer, provider, error = await generate(
                client,
                question,
                language,
                [{**context, "objects": []}],
                [jpeg],
                allow_cloud=True,
                owner="explicit-provider-smoke",
            )
            report["provider_requests"] += 1
            report["real_tests"].append(
                {
                    "kind": "vision",
                    "language": language,
                    "status": "PASS" if provider == "gemini" and answer else "FAIL",
                    "error": error,
                    "response_ms": round((time.perf_counter() - started) * 1000, 2),
                    "quality": "human review required",
                    "input": "authored sign; memory context fixture, not Supabase",
                }
            )
            if error == "GEMINI_RATE_OR_QUOTA":
                return report
    for language, path in [("en", args.audio_en), ("fr", args.audio_fr)]:
        if path:
            report["real_tests"].append(await live_probe(language, path))
            report["provider_requests"] += 1
        else:
            report["real_tests"].append(
                {
                    "kind": "live",
                    "language": language,
                    "status": "NOT TESTED",
                    "reason": "explicit consented test WAV not supplied",
                }
            )
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-provider-tests", action="store_true")
    parser.add_argument("--audio-en", type=Path)
    parser.add_argument("--audio-fr", type=Path)
    args = parser.parse_args()
    os.environ.update(demo_gemini(Path(__file__).resolve().parents[1]))
    try:
        report = asyncio.run(run(args))
    except CloudError as error:
        report = {"status": "BLOCKED", "error": error.code, "provider_success": False}
    except Exception as error:
        report = {
            "status": "FAIL",
            "error": type(error).__name__,
            "provider_success": False,
        }  # Never expose key-bearing exception messages.
    if "vision" in report:
        report.update(
            vision=policy.eligibility("vision"), live=policy.eligibility("live")
        )
    path = Path("evidence/test-results/gemini-provider-status.json")
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    return int(
        report.get("status") in ("BLOCKED", "FAIL")
        or bool(report.get("vision", {}).get("error"))
        or bool(report.get("live", {}).get("error"))
    )


if __name__ == "__main__":
    raise SystemExit(main())
