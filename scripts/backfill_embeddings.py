"""Explicit owner-scoped backfill, no image downloads/deletion or service key."""

import argparse
import asyncio
import os

import httpx
from dotenv import load_dotenv

from backend.repositories.supabase_repository import (
    AuthService,
    Config,
    SupabaseRepository,
)
from backend.services.memory.embeddings import Embedder


async def main(limit):
    load_dotenv()
    token = os.environ["SUPABASE_BACKFILL_USER_TOKEN"]
    model = Embedder(
        os.environ.get("EMBEDDING_MODEL_DIR", "models/multilingual-minilm")
    )
    async with httpx.AsyncClient(timeout=20) as client:
        config = Config.environment()
        user = await AuthService(config, client).verify(token)
        repo = SupabaseRepository(config, client, user)
        count = 0
        for row in await repo.search(limit=limit):
            text = row["text"] + " " + ", ".join(o["label"] for o in row["objects"])
            if not text.strip():
                continue
            await repo.embed_observation(row["id"], model.encode(text), model.model_id)
            count += 1
        print("Owner-scoped embeddings written:", count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.limit <= 50:
        parser.error("limit must be between 1 and 50")
    asyncio.run(main(args.limit))
