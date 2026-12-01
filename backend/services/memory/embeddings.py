"""Offline multilingual sentence embeddings; pretrained assets only, no text sent out."""

import hashlib
from pathlib import Path
from threading import Lock

import numpy as np


class Embedder:
    model_id = "multilingual-minilm-e8f8c211-quint8-v1"

    def __init__(self, directory):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(directory)
        digest = hashlib.sha256(
            (root / "model_quint8_avx2.onnx").read_bytes()
        ).hexdigest()
        if digest != "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f":
            raise ValueError("Embedding model hash mismatch")
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(root / "model_quint8_avx2.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.lock = Lock()

    def encode(self, text):
        with self.lock:
            encoded = self.tokenizer.encode(text[:12000])
            data = {
                "input_ids": np.array([encoded.ids], np.int64),
                "attention_mask": np.array([encoded.attention_mask], np.int64),
                "token_type_ids": np.array([encoded.type_ids], np.int64),
            }
            inputs = {item.name: data[item.name] for item in self.session.get_inputs()}
            hidden = self.session.run(None, inputs)[0]
            mask = data["attention_mask"][..., None]
            vector = (hidden * mask).sum(axis=1) / mask.sum(axis=1).clip(1)
            vector = vector[0]
            vector = vector / max(float(np.linalg.norm(vector)), 1e-12)
            if vector.shape != (384,) or not np.isfinite(vector).all():
                raise ValueError("Invalid embedding")
            return vector.tolist()
