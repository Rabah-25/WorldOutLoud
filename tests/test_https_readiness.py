import socket

import httpx
import pytest

from scripts.https_readiness import wait_ready


def test_dns_propagation_is_retried_before_trusted_endpoint_is_announced():
    ticks = [0]
    events = []

    def resolve(*args, **kwargs):
        if ticks[0] < 4:
            raise socket.gaierror(11001, "not ready")
        return [("normal",)]

    def handler(request):
        if request.url.path == "/api/config":
            return httpx.Response(200, json={"demo_instance": "owned"})
        if request.url.path == "/api/status":
            return httpx.Response(401)
        return httpx.Response(200, text="<title>WorldOutLoud</title>")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = wait_ready(
            "https://demo.test",
            "owned",
            10,
            resolver=resolve,
            client=client,
            now=lambda: ticks[0],
            pause=lambda n: ticks.__setitem__(0, ticks[0] + n),
            events=events,
        )
    assert (
        result["status"] == "PASS"
        and events[0]["stage"] == "DNS_NOT_READY"
        and events[-1]["stage"] == "READY"
    )


@pytest.mark.parametrize(
    "marker,gate,expected",
    [("wrong", 401, "INSTANCE_MISMATCH"), ("owned", 200, "AUTH_GATE_FAILED")],
)
def test_wrong_instance_or_open_private_route_never_becomes_ready(
    marker, gate, expected
):
    ticks = [0]

    def handler(r):
        return (
            httpx.Response(200, json={"demo_instance": marker})
            if r.url.path == "/api/config"
            else httpx.Response(gate)
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(RuntimeError, match=expected):
            wait_ready(
                "https://demo.test",
                "owned",
                2,
                resolver=lambda *a, **k: [],
                client=client,
                now=lambda: ticks[0],
                pause=lambda n: ticks.__setitem__(0, ticks[0] + n),
            )


def test_issued_hostname_is_not_probed_before_tunnel_registration():
    from scripts.https_readiness import registered_endpoint

    log = b"https://generated-fixture.trycloudflare.com"
    assert registered_endpoint(log) is None
    assert (
        registered_endpoint(log + b" Registered tunnel connection")
        == "https://generated-fixture.trycloudflare.com"
    )
