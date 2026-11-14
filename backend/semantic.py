"""Optional local multilingual semantic retrieval; downloads only when explicitly enabled."""
import numpy as np


class SemanticSearch:
    def __init__(self, model_path):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_path)

    def search(self, query, rows, limit=3):
        if not rows:
            return []
        texts = [r['text'] + ' ' + ' '.join(o['label'] for o in r['objects']) for r in rows]
        vectors = self.model.encode([query] + texts, normalize_embeddings=True)
        scores = vectors[1:] @ vectors[0]
        return [rows[i] for i in np.argsort(-scores)[:limit] if scores[i] >= 0.3]
