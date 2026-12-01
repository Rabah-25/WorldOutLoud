import pytest

from backend.repositories.supabase_repository import CloudError
from backend.services.assistant import gemini_policy
from backend.services.assistant.live import (
    image_budget,
    image_budgets,
    image_permission,
)


def test_reconnect_and_language_switch_do_not_renew_the_test_image_allowance():
    image_budgets.clear()
    first = image_budget("owner", "Acceptance-01", 1, now=1)
    first["count"] = 1
    resumed = image_budget("owner", "Acceptance-01", 3, now=120)
    assert resumed is first and resumed["count"] == 1 and resumed["limit"] == 1
    assert image_budget("other", "Acceptance-01", 1, now=121)["count"] == 0


def test_image_budget_rejects_malformed_limits_and_scopes():
    for limit in (True, 4, -1, "3"):
        with pytest.raises(CloudError):
            image_budget("owner", "valid", limit, now=1)
    with pytest.raises(CloudError):
        image_budget("owner", "private/url", 1, now=1)


def test_ongoing_consent_has_no_lifetime_three_image_ceiling_but_reserves_every_image(
    monkeypatch,
):
    image_budgets.clear()
    reservations = []
    monkeypatch.setattr(
        gemini_policy,
        "reserve",
        lambda kind, tokens: reservations.append((kind, tokens)),
    )
    visual = image_budget("owner", "ongoing", now=1)
    for number in range(8):
        digest = bytes([number])
        now = number * 2 + 10
        assert image_permission(visual, digest, now=now) is None
        visual.update(hash=digest, count=visual["count"] + 1, last_sent=now)
    assert visual["count"] == 8 and reservations == [("live", 4096)] * 8
    assert image_permission(visual, digest, now=100) == "already_supplied"
    assert len(reservations) == 8


def test_finite_allowance_and_real_quota_failure_cannot_be_bypassed(monkeypatch):
    image_budgets.clear()
    finite = image_budget("owner", "finite", 1, now=1)
    finite["count"] = 1

    def reject(*args):
        raise CloudError("GEMINI_LOCAL_QUOTA_GUARD")

    monkeypatch.setattr(gemini_policy, "reserve", reject)
    assert image_permission(finite, b"new", now=10) == "bounded_image_allowance_used"
    assert image_budget("owner", "finite", now=2)["limit"] == 1
    ongoing = image_budget("owner", "new", now=2)
    with pytest.raises(CloudError, match="GEMINI_LOCAL_QUOTA_GUARD"):
        image_permission(ongoing, b"new", now=10)
    assert ongoing["count"] == 0
