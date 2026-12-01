"""Verify normal DNS, stock TLS, exact backend instance and anonymous auth gate."""

import re
import socket
import ssl
import time
from urllib.parse import urlsplit

import httpx


def registered_endpoint(log):
    found = re.search(rb"https://[a-z0-9-]+\.trycloudflare\.com", log)
    return (
        found[0].decode() if found and b"Registered tunnel connection" in log else None
    )


def category(error):
    cause = error
    while cause is not None:
        if isinstance(cause, ssl.SSLError):
            return "TLS_FAILED"
        cause = cause.__cause__
    return "HTTPS_UNAVAILABLE"


def wait_ready(
    endpoint,
    marker,
    timeout=180,
    *,
    resolver=socket.getaddrinfo,
    client=None,
    now=time.monotonic,
    pause=time.sleep,
    events=None,
    instance_field="demo_instance",
    expected_environment=None,
    expected_project_ref=None,
):
    parsed = urlsplit(endpoint)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise ValueError("HTTPS_ORIGIN_REQUIRED")
    own = client is None
    client = client or httpx.Client(timeout=4, follow_redirects=False)
    start = now()
    last = "DNS_NOT_READY"
    try:
        while now() - start < timeout:
            try:
                resolver(parsed.hostname, 443, type=socket.SOCK_STREAM)
            except OSError:
                last = "DNS_NOT_READY"
            else:
                try:
                    config = client.get(endpoint + "/api/config")
                    if config.status_code != 200:
                        last = "CONFIG_HTTP_" + str(config.status_code)
                    elif (
                        not isinstance(config.json(), dict)
                        or config.json().get(instance_field) != marker
                    ):
                        last = "INSTANCE_MISMATCH"
                    elif (
                        expected_environment
                        and config.json().get("deployment_environment")
                        != expected_environment
                    ):
                        last = "ENVIRONMENT_MISMATCH"
                    elif (
                        expected_project_ref
                        and config.json().get("supabase_project_ref")
                        != expected_project_ref
                    ):
                        last = "PROJECT_MISMATCH"
                    elif client.get(endpoint + "/api/status").status_code != 401:
                        last = "AUTH_GATE_FAILED"
                    else:
                        page = client.get(endpoint + "/")
                        if page.status_code == 200 and "WorldOutLoud" in page.text:
                            if events is not None:
                                events.append(
                                    {
                                        "elapsed_seconds": round(now() - start, 2),
                                        "stage": "READY",
                                    }
                                )
                            return {
                                "status": "PASS",
                                "normal_dns": True,
                                "tls_verified": True,
                                "instance_match": True,
                                "anonymous_denied": True,
                                "dashboard": True,
                                "elapsed_seconds": round(now() - start, 2),
                            }
                        last = "DASHBOARD_UNAVAILABLE"
                except ValueError:
                    last = "INVALID_CONFIG_RESPONSE"
                except httpx.RequestError as error:
                    last = category(error)
            if events is not None:
                events.append(
                    {"elapsed_seconds": round(now() - start, 2), "stage": last}
                )
            pause(min(2, max(0, timeout - (now() - start))))
        raise RuntimeError(last)
    finally:
        if own:
            client.close()
