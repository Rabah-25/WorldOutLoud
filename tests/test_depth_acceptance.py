from scripts.measure_quest_depth import grade, summary


def test_measured_depth_only_scores_unambiguous_valid_surfaces():
    target = {
        "label": "chair",
        "confidence": 0.9,
        "range_m": 1.1,
        "distance_status": "approximate_current_depth",
        "normal_confidence": 1,
    }
    row = grade([target], "chair", 1)
    assert abs(row["absolute_error_m"] - 0.1) < 1e-6
    assert grade([target, target], "chair", 1)["estimated_m"] is None
    assert (
        grade([{**target, "distance_status": "depth_low_confidence"}], "chair", 1)[
            "estimated_m"
        ]
        is None
    )
    assert (
        grade([{**target, "range_m": float("nan")}], "chair", 1)["estimated_m"] is None
    )
    assert grade([target], "bottle", 1)["estimated_m"] is None


def test_missing_measurements_never_become_zero_error_or_perfect_coverage():
    failed = {"estimated_m": None, "status": "depth_not_ready"}
    assert summary([failed])["mean_absolute_error_m"] is None
    assert summary([failed])["success_percent"] == 0
    good = grade(
        [
            {
                "label": "chair",
                "confidence": 0.9,
                "range_m": 2.2,
                "distance_status": "approximate_current_depth",
            }
        ],
        "chair",
        2,
    )
    value = summary([failed, good])
    assert value["success_percent"] == 50
    assert abs(value["median_absolute_error_m"] - 0.2) < 1e-6
