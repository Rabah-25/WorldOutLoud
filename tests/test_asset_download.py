from io import BytesIO

import pytest

from scripts.fetch_local_assets import fetch


def test_truncated_response_is_not_published(tmp_path, monkeypatch):
    response = BytesIO(b"partial")
    response.headers = {"Content-Length": "100"}
    monkeypatch.setattr(
        "scripts.fetch_local_assets.urllib.request.urlopen",
        lambda *args, **kwargs: response,
    )
    target = tmp_path / "asset.tgz"
    with pytest.raises(ValueError, match="Incomplete asset download"):
        fetch("https://example.invalid/asset.tgz", target)
    assert not target.exists()
    assert target.with_suffix(".tgz.partial").read_bytes() == b"partial"
