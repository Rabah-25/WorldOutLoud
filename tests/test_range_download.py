import hashlib

import httpx
import pytest

from scripts.range_download import ranged_fetch


def test_ranged_asset_exact_content_and_resume_without_network(tmp_path, monkeypatch):
    data = b"public model bytes"
    calls = []
    original = httpx.Client

    def handler(request):
        span = request.headers["Range"].removeprefix("bytes=")
        start, end = map(int, span.split("-"))
        calls.append(span)
        return httpx.Response(
            206,
            headers={"Content-Range": f"bytes {start}-{end}/{len(data)}"},
            content=data[start : end + 1],
        )

    monkeypatch.setattr(
        "scripts.range_download.httpx.Client",
        lambda **kw: original(transport=httpx.MockTransport(handler)),
    )
    target = tmp_path / "asset.gguf"
    sha = hashlib.sha256(data).hexdigest()
    ranged_fetch("https://public.invalid/asset", target, len(data), sha, chunk=8)
    assert target.read_bytes() == data and len(calls) == 3
    ranged_fetch("https://public.invalid/asset", target, len(data), sha, chunk=8)
    assert len(calls) == 3


def test_wrong_range_and_corrupt_asset_never_replace_existing_file(
    tmp_path, monkeypatch
):
    original = httpx.Client
    target = tmp_path / "model.gguf"
    target.write_bytes(b"preserve")
    monkeypatch.setattr(
        "scripts.range_download.httpx.Client",
        lambda **kw: original(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(200, content=b"whole file")
            )
        ),
    )
    with pytest.raises(RuntimeError, match="exact bounded"):
        ranged_fetch("https://public.invalid/asset", target, 4, "f" * 64)
    assert target.read_bytes() == b"preserve"
    monkeypatch.setattr(
        "scripts.range_download.httpx.Client",
        lambda **kw: original(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(
                    206, headers={"Content-Range": "bytes 0-3/4"}, content=b"fake"
                )
            )
        ),
    )
    with pytest.raises(RuntimeError, match="hash mismatch"):
        ranged_fetch("https://public.invalid/asset", target, 4, "f" * 64)
    assert target.read_bytes() == b"preserve"


def test_official_cdn_redirect_reused_without_repeated_resolve_requests(
    tmp_path, monkeypatch
):
    data = b"known public bytes"
    original = httpx.Client
    heads = []

    def handler(request):
        if request.method == "HEAD":
            heads.append(request.url.host)
            return httpx.Response(
                302, headers={"Location": "https://cdn.hf.co/public-model"}
            )
        assert request.url.host == "cdn.hf.co"
        start, end = map(
            int, request.headers["Range"].removeprefix("bytes=").split("-")
        )
        return httpx.Response(
            206,
            headers={"Content-Range": f"bytes {start}-{end}/{len(data)}"},
            content=data[start : end + 1],
        )

    monkeypatch.setattr(
        "scripts.range_download.httpx.Client",
        lambda **kw: original(transport=httpx.MockTransport(handler)),
    )
    target = tmp_path / "public.gguf"
    ranged_fetch(
        "https://huggingface.co/author/public-model",
        target,
        len(data),
        hashlib.sha256(data).hexdigest(),
        chunk=4,
    )
    assert target.read_bytes() == data and heads == ["huggingface.co"]
