import base64
import json
from pathlib import Path

from scripts.hil_auth_probe import issuer_host


def test_issuer_inspection_never_returns_token_or_account_claims():
    payload = (
        base64.urlsafe_b64encode(
            json.dumps(
                {"iss": "https://fixture.supabase.co/auth/v1", "sub": "private-user"}
            ).encode()
        )
        .decode()
        .rstrip("=")
    )
    assert issuer_host("header." + payload + ".signature") == "fixture.supabase.co"


def test_hardware_bridge_is_compile_isolated_and_loopback_only():
    source = Path(
        "quest/WorldOutLoud/Assets/WorldOutLoud/Runtime/QuestHardwareTest.cs"
    ).read_text()
    assert source.startswith(
        "#if WORLDOUTLOUD_HIL && UNITY_ANDROID && DEVELOPMENT_BUILD"
    )
    assert "new TcpListener(IPAddress.Loopback" in source
    assert "session.Config.allow_cloud_images = true" not in source
    assert 'verify.SetRequestHeader("Authorization"' in source
    assert (
        "WORLDOUTLOUD_HIL_BUILD"
        in Path(
            "quest/WorldOutLoud/Assets/WorldOutLoud/Editor/BuildQuest.cs"
        ).read_text()
    )
