from scripts.observe_production_quest import public_report


def test_public_health_evidence_removes_observation_identifiers_without_changing_measurements():
    private = {
        "samples": [
            {
                "camera_fps": 27,
                "pipeline": {
                    "storage": {
                        "latest": {
                            "id": "private-observation-reference",
                            "timestamp": "fixture-time",
                        }
                    },
                    "voice": {"images_sent": 6},
                },
            }
        ]
    }
    public = public_report(private)
    assert "private-observation-reference" not in str(public)
    assert (
        private["samples"][0]["pipeline"]["storage"]["latest"]["id"]
        == "private-observation-reference"
    )
    assert public["samples"][0]["camera_fps"] == 27
    assert public["samples"][0]["pipeline"]["voice"]["images_sent"] == 6
