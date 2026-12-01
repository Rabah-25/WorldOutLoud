"""Fetch public pretrained assets only. No account, inference API or application data."""

import argparse
import hashlib
import urllib.request
from pathlib import Path

REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
MODEL_HASH = "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f"


def fetch(url, path, digest=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def checksum(file):
        with file.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    if path.exists() and (digest is None or checksum(path) == digest):
        return
    part = path.with_suffix(path.suffix + ".partial")
    with urllib.request.urlopen(url, timeout=60) as source, part.open("wb") as target:
        while chunk := source.read(65536):
            target.write(chunk)
        expected = source.headers.get("Content-Length")
        if expected and target.tell() != int(expected):
            raise ValueError("Incomplete asset download: " + path.name)
    if digest and checksum(part) != digest:
        raise ValueError("Asset hash mismatch: " + path.name)
    part.replace(path)
    print("Fetched", path.name, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--semantic", action="store_true")
    args = parser.parse_args()
    for lang, digest in [
        ("eng", "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"),
        ("fra", "ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca"),
    ]:
        fetch(
            "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"
            + lang
            + ".traineddata",
            "models/tessdata/" + lang + ".traineddata",
            digest,
        )
    if args.semantic:
        base = (
            "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/"
            + REVISION
            + "/"
        )
        fetch(
            base + "onnx/model_quint8_avx2.onnx",
            "models/multilingual-minilm/model_quint8_avx2.onnx",
            MODEL_HASH,
        )
        fetch(base + "tokenizer.json", "models/multilingual-minilm/tokenizer.json")
        fetch(base + "README.md", "models/multilingual-minilm/README.md")


if __name__ == "__main__":
    main()
