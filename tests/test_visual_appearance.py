from backend.services.assistant.answers import intent
from backend.services.assistant.reasoning import grounded


def test_appearance_question_is_not_forced_to_object_name_only():
    assert intent("What color is the chair?")[1] == "appearance"
    assert intent("De quelle couleur est la chaise ?")[1] == "appearance"
    assert intent("Is the chair safe?")[1] == "safety"


def test_confirmed_compound_label_french_alias_is_not_rejected_as_unknown_object():
    evidence = [{"objects": [{"label": "dining table", "confidence": 0.9}]}]
    assert grounded("Une table.", evidence)
    assert not grounded("A table and a bottle.", evidence)
