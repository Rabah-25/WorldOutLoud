"""Explicit real-provider comparison using only an authored typed sentence, no image/mic input."""

import argparse
import asyncio
import base64
import json
import os
import time
from pathlib import Path

import websockets
from dotenv import dotenv_values

from backend.services.assistant import gemini_policy as policy
from backend.services.assistant.live import setup


async def compare():
    results = []
    phrase = (
        "WorldOutLoud is ready to describe your surroundings in English and French."
    )
    for cap in (128, 512):
        model = policy.reserve("live", 16000)
        row = {
            "output_token_cap": cap,
            "input": "authored typed phrase; not microphone",
            "output_samples": 0,
            "complete": False,
            "interrupted": False,
        }
        transcript = ""
        started = time.monotonic()
        url = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
        async with websockets.connect(
            url,
            additional_headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            open_timeout=15,
            max_size=2000000,
        ) as ws:
            config = setup(model, "en")
            config["setup"]["generationConfig"]["maxOutputTokens"] = cap
            await ws.send(json.dumps(config))
            ready = json.loads(await asyncio.wait_for(ws.recv(), 20))
            if "setupComplete" not in ready:
                raise RuntimeError("PROVIDER_SETUP_FAILED")
            policy.success(model)
            await ws.send(
                json.dumps(
                    {
                        "clientContent": {
                            "turns": [
                                {
                                    "role": "user",
                                    "parts": [
                                        {
                                            "text": "Say exactly this one sentence, without adding anything: "
                                            + phrase
                                        }
                                    ],
                                }
                            ],
                            "turnComplete": True,
                        }
                    }
                )
            )
            async with asyncio.timeout(35):
                async for raw in ws:
                    event = json.loads(raw)
                    content = event.get("serverContent", {})
                    if "error" in event:
                        raise RuntimeError("PROVIDER_ERROR")
                    if "usageMetadata" in event:
                        row["usage"] = {
                            k: event["usageMetadata"].get(k)
                            for k in (
                                "responseTokenCount",
                                "thoughtsTokenCount",
                                "totalTokenCount",
                            )
                        }
                    transcript += content.get("outputTranscription", {}).get("text", "")
                    row["interrupted"] |= bool(content.get("interrupted"))
                    for part in content.get("modelTurn", {}).get("parts", []):
                        inline = part.get("inlineData", {})
                        if inline.get("mimeType", "").startswith("audio/pcm"):
                            row["output_samples"] += (
                                len(base64.b64decode(inline["data"])) // 2
                            )
                    if row["output_samples"] > 24000 * 15:
                        raise RuntimeError("BOUNDED_AUDIO_OUTPUT_LIMIT")
                    if content.get("turnComplete"):
                        row["complete"] = True
                        break
        row.update(
            elapsed_ms=round((time.monotonic() - started) * 1000),
            output_seconds=round(row["output_samples"] / 24000, 3),
            transcript_characters=len(transcript),
            expected_last_word_present="French" in transcript,
        )
        results.append(row)
    return {
        "scope": "real Gemini provider; authored text, not physical microphone acceptance",
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-provider-tests", action="store_true")
    args = parser.parse_args()
    if not args.run_provider_tests:
        raise SystemExit("NOT RUN: explicit real-provider flag required")
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    os.environ.update(
        {k: v for k, v in dotenv_values(root / ".env").items() if v is not None}
    )
    report = asyncio.run(compare())
    (root / "evidence/test-results/live-output-token-comparison.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    main()
