"""Bounded verified public asset download shared by Quest SDK recovery."""

import concurrent.futures
import hashlib
import math
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx


def ranged_fetch(url, path, size, digest, chunk=1024 * 1024, workers=6):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def checksum(file):
        with file.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    if path.exists() and checksum(path) == digest:
        return
    folder = path.parent / (path.name + ".parts-" + str(chunk))
    folder.mkdir(exist_ok=True)
    direct = url
    refreshed = -math.inf

    def download_url():
        nonlocal direct, refreshed
        if (
            urlsplit(url).hostname == "huggingface.co"
            and time.monotonic() - refreshed > 1200
        ):
            result = client.head(url, follow_redirects=False)
            target = result.headers.get("location", "")
            parsed = urlsplit(target)
            if (
                result.status_code in (302, 303, 307)
                and parsed.scheme == "https"
                and (parsed.hostname or "").endswith((".hf.co", ".huggingface.co"))
            ):
                direct = target
            refreshed = time.monotonic()
        return direct

    def part(index):
        start = index * chunk
        end = min(size, (index + 1) * chunk) - 1
        target = folder / str(index)
        if target.exists() and target.stat().st_size == end - start + 1:
            return
        for attempt in range(3):
            try:
                began = time.monotonic()
                endpoint = download_url()
                if endpoint == url:
                    endpoint += f"?download=true&part={index}&range={start}-{end}"
                with client.stream(
                    "GET", endpoint, headers={"Range": f"bytes={start}-{end}"}
                ) as source:
                    if (
                        source.status_code != 206
                        or source.headers.get("Content-Range")
                        != f"bytes {start}-{end}/{size}"
                    ):
                        raise RuntimeError("Expected exact bounded range response")
                    data = bytearray()
                    for block in source.iter_bytes(65536):
                        data.extend(block)
                        if len(data) > end - start + 1 or time.monotonic() - began > 60:
                            raise RuntimeError("Asset chunk exceeded size/time bound")
                if len(data) != end - start + 1:
                    raise RuntimeError("Incomplete asset chunk")
                target.write_bytes(data)
                return
            except (httpx.RequestError, RuntimeError):
                if attempt == 2:
                    raise

    with httpx.Client(
        transport=httpx.HTTPTransport(local_address="0.0.0.0"),
        limits=httpx.Limits(max_connections=workers, max_keepalive_connections=workers),
        timeout=20,
        follow_redirects=True,
        trust_env=False,
    ) as client:
        download_url()
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
        try:
            futures = [
                pool.submit(part, index) for index in range(math.ceil(size / chunk))
            ]
            for future in concurrent.futures.as_completed(futures):
                future.result()
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
    temporary = path.with_suffix(path.suffix + ".partial")
    with temporary.open("wb") as target:
        for index in range(math.ceil(size / chunk)):
            target.write((folder / str(index)).read_bytes())
    if checksum(temporary) != digest:
        raise RuntimeError("Asset hash mismatch")
    temporary.replace(path)
    print("Verified", path.name)
