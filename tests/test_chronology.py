from conftest import USER_A

from backend.services.assistant.answers import observations_before


def test_ordered_recall_rejects_missing_anchor_bad_time_and_simultaneous_rows():
    rows = [
        {"id": "same", "timestamp": "2026-11-21T12:00:00Z", "objects": []},
        {
            "id": "anchor",
            "timestamp": "2026-11-21T12:00:00Z",
            "objects": [{"label": "chair", "confidence": 0.9}],
        },
        {"id": "old", "timestamp": "2026-11-21T11:59:00Z", "objects": []},
        {"id": "bad", "timestamp": "bad", "objects": []},
    ]
    assert [x["id"] for x in observations_before(rows, "chair")] == ["old"]
    assert observations_before(rows, "backpack") == []


def test_before_chair_answers_only_from_earlier_same_session(client, cloud):
    sid = "11111111-2222-4333-8444-555555555555"
    other = "11111111-2222-4333-8444-666666666666"
    cloud.sessions[sid] = USER_A
    cloud.sessions[other] = USER_A
    for key, minute, label, session in [
        ("book", 0, "book", sid),
        ("bottle", 1, "bottle", sid),
        ("chair", 2, "chair", sid),
        ("after", 3, "backpack", sid),
        ("wrong", 0, "laptop", other),
    ]:
        cloud.rows[key] = {
            "id": key,
            "user_id": USER_A,
            "session_id": session,
            "status": "ready",
            "timestamp": f"2026-11-21T12:0{minute}:00Z",
            "text": "",
            "info": "",
            "objects": [{"label": label, "confidence": 0.9}],
        }
    for language, question in [
        ("en", "What did we see before the chair?"),
        ("fr", "Que voyions-nous avant la chaise ?"),
    ]:
        data = client.post(
            "/api/ask",
            headers={"Authorization": "Bearer user-a"},
            json={"question": question, "language": language, "session_id": sid},
        ).json()
        assert (
            data["intent"] == "chronology"
            and data["evidence"] == ["book", "bottle"]
            and data["provider"] == "evidence-only"
        )
    isolated = client.post(
        "/api/ask",
        headers={"Authorization": "Bearer user-b"},
        json={"question": "What did we see before the chair?", "session_id": sid},
    ).json()
    assert isolated["evidence"] == []
