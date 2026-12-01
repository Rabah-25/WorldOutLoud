"""Opt-in real Live audio-output + disposable memory test using an authored sign.
Text prompts do not establish microphone recognition or physical speaker playback.
No provider request by default; no existing database record is deleted or changed.
"""

import argparse
import asyncio
import base64
import io
import json
import os
import time
import wave
from pathlib import Path
from uuid import uuid4

import httpx
import websockets
from dotenv import dotenv_values

from backend.repositories.supabase_repository import (
    AuthService,
    CloudError,
    Config,
    SupabaseRepository,
)
from backend.services.assistant import gemini_policy as policy
from backend.services.assistant.live import setup
from backend.services.vision.privacy import protected_jpeg
from scripts.check_config import demo_gemini
from scripts.preflight import capacity, validate_target

progress = {}

URL = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"


async def conversation(language, repo, sid):
    model = policy.reserve("live", 16000)
    started = time.perf_counter()
    turns = []
    tool_calls = 0
    images = 0
    async with websockets.connect(
        URL,
        additional_headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        open_timeout=15,
        max_size=2000000,
    ) as provider:
        config = setup(model, language)
        config["setup"]["generationConfig"]["maxOutputTokens"] = 256
        await provider.send(json.dumps(config))
        event = json.loads(await asyncio.wait_for(provider.recv(), 20))
        if "setupComplete" not in event:
            raise CloudError("GEMINI_LIVE_SETUP_REJECTED")
        policy.success(model)
        prompts = [
            "Use search_memory to recall the earlier sign, then say its exact room number in "
            + language
            + ".",
            "What was that room number again? Answer briefly in " + language + ".",
        ]
        for number, prompt in enumerate(prompts):
            await provider.send(
                json.dumps(
                    {
                        "clientContent": {
                            "turns": [{"role": "user", "parts": [{"text": prompt}]}],
                            "turnComplete": True,
                        }
                    }
                )
            )
            audio = bytearray()
            transcript = ""
            interrupted = False
            turn_start = time.perf_counter()
            async with asyncio.timeout(35):
                while True:
                    event = json.loads(await provider.recv())
                    if "error" in event:
                        if event["error"].get("code") == 429:
                            policy.quota("live")
                        raise CloudError(
                            "GEMINI_RATE_OR_QUOTA"
                            if event["error"].get("code") == 429
                            else "GEMINI_LIVE_PROVIDER_ERROR"
                        )
                    responses = []
                    for call in event.get("toolCall", {}).get("functionCalls", [])[:4]:
                        rows = (
                            await repo.session_evidence(sid, limit=1)
                            if call.get("name") == "search_memory"
                            else []
                        )
                        tool_calls += bool(rows)
                        result = {
                            "observations": [
                                {"text": row["text"], "timestamp": row["timestamp"]}
                                for row in rows
                            ]
                        }
                        if rows and images < 1:
                            jpeg = protected_jpeg(await repo.image(rows[0]["id"]))
                            await provider.send(
                                json.dumps(
                                    {
                                        "realtimeInput": {
                                            "video": {
                                                "mimeType": "image/jpeg",
                                                "data": base64.b64encode(jpeg).decode(),
                                            }
                                        }
                                    }
                                )
                            )
                            images += 1
                        responses.append(
                            {"id": call["id"], "name": call["name"], "response": result}
                        )
                    if responses:
                        await provider.send(
                            json.dumps(
                                {"toolResponse": {"functionResponses": responses}}
                            )
                        )
                    content = event.get("serverContent", {})
                    transcript += content.get("outputTranscription", {}).get("text", "")
                    interrupted |= content.get("interrupted", False)
                    for part in content.get("modelTurn", {}).get("parts", []):
                        inline = part.get("inlineData", {})
                        if inline.get("mimeType", "").startswith("audio/pcm"):
                            audio.extend(base64.b64decode(inline["data"]))
                            if len(audio) > 24000 * 2 * 30:
                                raise CloudError("LIVE_TEST_AUDIO_BUDGET")
                    if content.get("turnComplete"):
                        break
            path = Path("tmp") / (
                "gemini38-live-" + language + "-turn" + str(number + 1) + ".wav"
            )
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(audio)
            turns.append(
                {
                    "turn": number + 1,
                    "generated_audio_samples": len(audio) // 2,
                    "output_transcription_present": bool(transcript),
                    "expected_room_number_present": "204" in transcript
                    or "deux cent quatre" in transcript.lower()
                    or "two hundred four" in transcript.lower(),
                    "response_ms": round((time.perf_counter() - turn_start) * 1000, 2),
                    "interruption_observed": interrupted,
                    "audio_file": path.as_posix(),
                }
            )
    return {
        "language": language,
        "status": "PASS"
        if all(
            t["generated_audio_samples"]
            and t["output_transcription_present"]
            and t["expected_room_number_present"]
            for t in turns
        )
        and tool_calls
        else "REVIEW",
        "turns": turns,
        "real_supabase_tool_reads": tool_calls,
        "authored_images_sent": images,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "input": "text, not recorded speech",
        "microphone_recognition": "NOT TESTED",
        "physical_playback": "NOT TESTED",
        "interruption_test": "NOT TESTED",
        "cleanup": "provider socket closed",
    }


async def run(root):
    os.environ.update(demo_gemini(root))
    policy.require("vision")
    policy.require("live")
    private = dotenv_values(root / ".env.disposable")
    production = dotenv_values(root / ".env")
    validate_target(private, production)
    headroom = await asyncio.to_thread(capacity, private, production, "B")
    if (
        headroom["capacity"]["observations"]["remaining"]
        < headroom["minimum_free"]["observations"] + 1
    ):
        raise CloudError("DEMO_TEST_HEADROOM_INSUFFICIENT")
    from PIL import Image, ImageDraw, ImageFont

    from backend.services.memory.embeddings import Embedder

    image = Image.new("RGB", (640, 160), "white")
    ImageDraw.Draw(image).text(
        (20, 40),
        "EXIT ROOM 204",
        font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 44),
        fill="black",
    )
    buf = io.BytesIO()
    image.save(buf, format="JPEG")
    jpeg = protected_jpeg(buf.getvalue())
    result = progress
    result.update(
        {
            "model": policy.LIVE_MODEL,
            "project_id": policy.PROJECT_ID,
            "input_consent": "explicit --allow-authored-sign; generated nonpersonal image and typed prompts",
            "provider_sessions": 0,
            "database_observations_created": 0,
            "existing_records_modified": 0,
            "production_operations": 0,
            "device_operations": 0,
            "conversations": [],
        }
    )
    config = Config(private["SUPABASE_URL"], private["SUPABASE_PUBLISHABLE_KEY"])
    sid = None
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        auth = AuthService(config, client)
        tokens = await auth.token(
            "password",
            {
                "email": private["SUPABASE_TEST_EMAIL_B"],
                "password": private["SUPABASE_TEST_PASSWORD_B"],
            },
        )
        principal = await auth.verify(tokens["access_token"])
        repo = SupabaseRepository(config, client, principal)
        try:
            session = await repo.start_session(
                "web", "Gemini38 authored sign " + uuid4().hex[:8]
            )
            sid = session
            saved = await repo.save(
                jpeg,
                "EXIT ROOM 204",
                [],
                100,
                sid,
                {
                    "source": "authored-consented-provider-smoke",
                    "not_physical_camera": True,
                },
            )
            result["database_observations_created"] += int(saved["saved"])
            embedder = await asyncio.to_thread(
                Embedder, root / production["EMBEDDING_MODEL_DIR"]
            )
            vector = await asyncio.to_thread(embedder.encode, "EXIT ROOM 204")
            await repo.embed_observation(saved["id"], vector, embedder.model_id)
            found = await repo.semantic_search(
                await asyncio.to_thread(embedder.encode, "sortie salle 204"),
                embedder.model_id,
                limit=5,
            )
            result["real_french_semantic_recall"] = any(
                row["id"] == saved["id"] for row in found
            )
            for language in ("en", "fr"):
                result["provider_sessions"] += 1
                result["conversations"].append(await conversation(language, repo, sid))
        finally:
            if sid:
                await repo.end_session(sid)
            await client.post(
                config.url + "/auth/v1/logout",
                params={"scope": "local"},
                headers=repo.headers,
            )
    result["status"] = (
        "PASS"
        if result["real_french_semantic_recall"]
        and all(c["status"] == "PASS" for c in result["conversations"])
        else "REVIEW"
    )
    result["fixture_retention"] = (
        "one newly generated sign retained under normal disposable retention; session ended, no deletion"
    )
    return result


async def interruption_probe(root):
    os.environ.update(demo_gemini(root))
    model = policy.reserve("live", 16000)
    interrupted = False
    audio_after = 0
    requested = False
    async with websockets.connect(
        URL,
        additional_headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        open_timeout=15,
        max_size=2000000,
    ) as provider:
        config = setup(model, "en")
        config["setup"]["generationConfig"]["maxOutputTokens"] = 512
        await provider.send(json.dumps(config))
        first = json.loads(await asyncio.wait_for(provider.recv(), 20))
        if "setupComplete" not in first:
            raise CloudError("GEMINI_LIVE_SETUP_REJECTED")
        policy.success(model)
        await provider.send(
            json.dumps(
                {
                    "clientContent": {
                        "turns": [
                            {
                                "role": "user",
                                "parts": [
                                    {
                                        "text": "Count aloud slowly from one to one hundred."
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
            while True:
                event = json.loads(await provider.recv())
                if "error" in event:
                    raise CloudError("GEMINI_LIVE_PROVIDER_ERROR")
                content = event.get("serverContent", {})
                interrupted |= content.get("interrupted", False)
                for part in content.get("modelTurn", {}).get("parts", []):
                    inline = part.get("inlineData", {})
                    if inline.get("mimeType", "").startswith("audio/pcm"):
                        if interrupted:
                            audio_after += len(base64.b64decode(inline["data"])) // 2
                        if not requested:
                            await provider.send(
                                json.dumps(
                                    {
                                        "clientContent": {
                                            "turns": [
                                                {
                                                    "role": "user",
                                                    "parts": [
                                                        {
                                                            "text": "Stop counting. Say stopped."
                                                        }
                                                    ],
                                                }
                                            ],
                                            "turnComplete": True,
                                        }
                                    }
                                )
                            )
                            requested = True
                if content.get("turnComplete") and interrupted and audio_after:
                    break
    return {
        "status": "PASS" if interrupted and audio_after else "REVIEW",
        "model": model,
        "provider_sessions": 1,
        "interruption_requested_after_actual_audio": requested,
        "provider_interrupted_event": interrupted,
        "generated_samples_after_interruption": audio_after,
        "input": "typed interruption, not physical voice barge-in",
        "microphone": "NOT TESTED",
        "database_writes": 0,
        "device_operations": 0,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-provider-tests", action="store_true")
    parser.add_argument("--allow-authored-sign", action="store_true")
    parser.add_argument("--interruption-only", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not args.run_provider_tests or not args.allow_authored_sign:
        print("NOT RUN: requires --run-provider-tests --allow-authored-sign")
        return 0
    try:
        report = asyncio.run(
            interruption_probe(root) if args.interruption_only else run(root)
        )
    except CloudError as error:
        report = {**progress, "status": "BLOCKED", "error": error.code}
    except Exception as error:
        report = {**progress, "status": "FAIL", "error": type(error).__name__}
    (
        root
        / "evidence/test-results"
        / (
            "gemini38-interruption-real.json"
            if args.interruption_only
            else "gemini38-live-real.json"
        )
    ).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
