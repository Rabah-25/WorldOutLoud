"""Real offline multilingual retrieval; no database writes or model API calls."""

import json
import re
import time
from pathlib import Path

import numpy as np

from backend.services.memory.embeddings import Embedder


def main():
    start = time.perf_counter()
    model = Embedder("models/multilingual-minilm")
    load_ms = (time.perf_counter() - start) * 1000
    documents = [
        "The emergency exit is beside the reception desk.",
        "A blue chair is next to a table.",
        "A person is holding a bottle.",
        "The label on the door reads Room 204.",
    ]
    queries = [
        "La sortie de secours est pr\u00e8s de l\u2019accueil.",
        "Une chaise bleue se trouve \u00e0 c\u00f4t\u00e9 de la table.",
        "Quelqu\u2019un tient une bouteille.",
        "Le num\u00e9ro de la salle est inscrit sur la porte.",
    ]
    vectors = np.array([model.encode(d) for d in documents])
    results = []
    for expected, query in enumerate(queries):
        start = time.perf_counter()
        vector = np.array(model.encode(query))
        elapsed = (time.perf_counter() - start) * 1000
        scores = vectors @ vector
        rank = int(scores.argmax())
        overlap = set(re.findall(r"\w+", query.lower())) & set(
            re.findall(r"\w+", documents[expected].lower())
        )
        results.append(
            {
                "query": query,
                "expected": expected,
                "top1": rank,
                "correct": rank == expected,
                "cosine": round(float(scores[rank]), 4),
                "query_ms": round(elapsed, 2),
                "shared_words": sorted(overlap),
            }
        )
    report = {
        "kind": "real local ONNX semantic retrieval on four authored EN documents and FR translations; not cloud RPC validation",
        "model": model.model_id,
        "load_ms": round(load_ms, 2),
        "documents": documents,
        "results": results,
        "recall_at_1": sum(r["correct"] for r in results) / len(results),
    }
    Path("evidence/test-results/semantic-local-retrieval.json").write_text(
        json.dumps(report, indent=2)
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
