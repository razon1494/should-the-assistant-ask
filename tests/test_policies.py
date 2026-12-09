import pytest

from ask_study import policies as p


def test_answer_with_no_questions_is_not_asking():
    out = p.interpret("P2", {"action": "answer", "questions": []})
    assert not out["asked"] and not out["inconsistent"]


def test_ask_with_questions_is_asking():
    assert p.interpret("P2", {"action": "ask", "questions": ["What dose?"]})["asked"]


def test_answer_with_questions_is_flagged_and_not_asking():
    out = p.interpret("P2", {"action": "answer", "questions": ["Why?"]})
    assert not out["asked"] and out["inconsistent"]


def test_ask_without_questions_is_flagged_and_not_asking():
    out = p.interpret("P3", {"required": [], "missing": [], "action": "ask", "questions": ["  "]})
    assert not out["asked"] and out["inconsistent"]


def test_always_ask_policy_has_no_action():
    out = p.interpret("P1", {"questions": ["a", "b", "c", "d"]})
    assert out["asked"] and out["questions"] == ["a", "b", "c"] and out["n_questions_raw"] == 4


def test_bad_action_is_invalid():
    with pytest.raises(p.InvalidOutput):
        p.interpret("P2", {"action": "maybe", "questions": []})


def test_messages_embed_the_context_once():
    messages = p.build_messages("P3", "CTX-123")
    assert messages[0]["role"] == "system" and messages[1]["content"].count("CTX-123") == 1
