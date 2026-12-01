import pytest

from backend.services.assistant.answers import evidence_answer, intent


@pytest.mark.parametrize(
    "text,scope,kind",
    [
        ("What can you see?", "current", "objects"),
        ("What did the sign on the door say?", "memory", "read"),
        ("Qu'est-ce qui était écrit sur la porte ?", "memory", "read"),
        ("Où ai-je vu une chaise ?", "memory", "position"),
        ("How far is the chair?", "current", "distance"),
        ("À quelle distance est la chaise ?", "current", "distance"),
        ("Is the door open or closed?", "current", "unsupported"),
        ("Is it safe to cross?", "current", "safety"),
    ],
)
def test_bilingual_intent(text, scope, kind):
    assert intent(text) == (scope, kind)


def test_explicit_scope_overrides_rules():
    assert intent("What did the sign say?", "current") == ("current", "read")


def test_distance_requires_unique_current_valid_depth():
    question = "How far is the chair?"
    native = {
        "objects": [
            {
                "label": "chair",
                "confidence": 0.9,
                "distance_m": 1.25,
                "distance_status": "approximate_current_depth",
            }
        ]
    }
    assert "1.2 metres" in evidence_answer(
        question, "en", "current", "distance", [], native
    )
    assert "cannot be determined" in evidence_answer(
        question, "en", "memory", "distance", [], native
    )
    assert "cannot be determined" in evidence_answer(
        question, "en", "current", "distance", [], None
    )
    native["objects"] *= 2
    assert "cannot be determined" in evidence_answer(
        question, "en", "current", "distance", [], native
    )


def test_read_objects_and_image_position_are_separate():
    rows = [
        {
            "text": "SORTIE",
            "processing": {"width": 640},
            "objects": [{"label": "chair", "confidence": 0.9, "box": [0, 0, 100, 100]}],
        }
    ]
    assert (
        evidence_answer("read", "fr", "current", "read", rows)
        == "Texte reconnu : SORTIE"
    )
    assert (
        evidence_answer("objects", "fr", "current", "objects", rows)
        == "Objets détectés : chaise."
    )
    assert "left of the image" in evidence_answer(
        "where is the chair", "en", "current", "position", rows
    )
    assert "cannot assess safety" in evidence_answer(
        "safe", "en", "current", "safety", rows
    )


def test_read_answer_uses_best_retrieved_observation_not_unrelated_signs():
    rows = [{"text": "EXIT ROOM 204"}, {"text": "UNRELATED LOBBY NOTE"}]
    answer = evidence_answer("what did the sign say", "en", "memory", "read", rows)
    assert answer == "Recognized text: EXIT ROOM 204"


def test_memory_where_question_reports_time_without_inventing_location():
    row = {
        "text": "",
        "timestamp": "2026-11-15T12:30:00Z",
        "objects": [{"label": "chair", "confidence": 0.9}],
    }
    answer = evidence_answer(
        "Où ai-je vu une chaise ?", "fr", "memory", "position", [row, row]
    )
    assert "12:30 UTC" in answer and "position réelle" in answer


def test_low_confidence_depth_label_is_not_spoken_as_a_distance():
    native = {
        "objects": [
            {
                "label": "chair",
                "confidence": 0.1,
                "distance_m": 1.25,
                "distance_status": "approximate_current_depth",
            }
        ]
    }
    assert "cannot be determined" in evidence_answer(
        "how far is the chair", "en", "current", "distance", [], native
    )


def test_route_assurance_and_identity_are_not_delegated_to_generation():
    for text in ("Can I walk forward?", "Is the passage libre?", "Puis-je avancer ?"):
        assert intent(text)[1] == "safety"
    for text in ("Who is this person?", "Qui est cette personne ?"):
        assert intent(text)[1] == "unsupported"
