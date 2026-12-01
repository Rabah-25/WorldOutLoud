import httpx
import pytest

from scripts.audit_dependencies import audit


def test_advisory_scanner_cannot_pass_an_incomplete_response():
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json={"results": []})
        )
    ) as client:
        with pytest.raises(ValueError, match="INCOMPLETE"):
            audit([("fixture", "1.0")], client)


def test_declared_dependency_vulnerability_is_reported():
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(
                200, json={"results": [{"vulns": [{"id": "test-advisory"}]}]}
            )
        )
    ) as client:
        result = audit([("fixture", "1.0")], client)
    assert (
        result["status"] == "FAIL"
        and result["findings"][0]["advisory"] == "test-advisory"
    )
