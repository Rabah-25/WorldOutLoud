"""Real-time duration admission survives network batching without reopening speech."""

import base64
import json
import time

from backend.services.assistant.live import AudioIngress, credential_lifetime


def test_legitimate_25hz_pcm_batched_by_network_is_not_a_rate_failure():
    guard = AudioIngress(now=0)
    # Three seconds of actual 40ms audio arriving together: old 60-packet guard killed this.
    assert all(guard.accept(1280, now=1) for _ in range(75))
    assert all(guard.accept(1280, now=1 + number * 0.04) for number in range(1, 251))


def test_excess_duration_is_bounded_and_recovers_without_ending_conversation():
    guard = AudioIngress(now=0)
    assert all(guard.accept(16000, now=0) for _ in range(10))
    assert not guard.accept(16000, now=0)
    assert guard.accept(16000, now=0.5)


def test_tiny_packet_flood_is_also_bounded_without_ending_the_session():
    guard = AudioIngress(now=0)
    assert all(guard.accept(2, now=0) for _ in range(256))
    assert not guard.accept(2, now=0)
    assert guard.accept(2, now=1)


def test_credential_lifetime_is_scheduling_only_and_handles_opaque_mock_tokens():
    payload = (
        base64.urlsafe_b64encode(json.dumps({"exp": 120}).encode()).decode().rstrip("=")
    )
    assert credential_lifetime("header." + payload + ".signature", now=100) == 20
    assert credential_lifetime("opaque") is None
