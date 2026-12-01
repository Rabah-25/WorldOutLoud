import asyncio
import json

import numpy as np

from backend.repositories.supabase_repository import CloudError
from backend.runtime import user_state as runtime
from backend.runtime.user_state import state_for


async def retrieve(repo, query="", since=None, until=None, label="", limit=50):
    if query and runtime.embedder is not None:
        vector = await asyncio.to_thread(runtime.embedder.encode, query)
        try:
            results = await repo.semantic_search(
                vector, runtime.embedder.model_id, query, since, until, label, limit
            )
            if results:
                # Preserve lexical hits from older rows that have no embedding yet.
                lexical = await repo.search(query, since, until, label, limit)
                merged = {}
                for row in lexical + results:
                    merged.setdefault(row["id"], row)
                return list(merged.values())[:limit]
        except CloudError:
            state_for(repo.principal).metrics["embedding_error"] = (
                "SEMANTIC_SEARCH_UNAVAILABLE"
            )
            # Additive migration/model availability must never disable working FTS.

    return await repo.search(query, since, until, label, limit)


async def scoped_search(repo, session_id, since, until, query, label="", limit=50):
    term = " ".join(filter(None, (query, label)))
    exact = await repo.session_evidence(session_id, since, until, term, limit=limit)
    if not query or runtime.embedder is None or len(exact) >= limit:
        return exact
    # Bound vector comparison to the latest 50 eligible observations of this session.
    candidates = await repo.session_evidence(
        session_id, since, until, label, limit=50, vectors=True
    )
    vector = await asyncio.to_thread(runtime.embedder.encode, query)
    ranked = []
    seen = {row["id"] for row in exact}
    for item in candidates:
        row = dict(item)
        stored = row.pop("embedding", None)
        model = row.pop("embedding_model", None)
        if not stored or row["id"] in seen or model != runtime.embedder.model_id:
            continue
        nums = json.loads(stored) if isinstance(stored, str) else stored
        if len(nums) != len(vector):
            continue
        score = float(np.dot(nums, vector))
        if score >= 0.4:
            ranked.append((score, row))
    return (
        exact
        + [row for _, row in sorted(ranked, key=lambda pair: pair[0], reverse=True)]
    )[:limit]
