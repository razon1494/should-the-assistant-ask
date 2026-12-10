import pytest

from ask_study import matcher
from ask_study.stats import cohen_kappa

CONTEXT = (
    "TASK OBJECTIVE:\nWrite essay questions\n\n"
    "PROCEDURE:\nRead the module.\n\n"
    "REQUIRED INPUT SECTIONS (from the task specification):\n* Module Content: weekly topics * Essay components: length\n\n"
    "EXPECTED OUTPUT SECTIONS:\n* Questions: 8-10 questions\n\n"
    "INPUT PROVIDED BY THE USER:\n**Essay components:**\n2,000 words"
)
TITLES = ["Module Content", "Essay components"]


def test_extracts_objective_and_input_spec_but_not_user_input():
    assert matcher.extract_objective(CONTEXT) == "Write essay questions"
    spec = matcher.extract_input_spec(CONTEXT)
    assert spec.startswith("* Module Content") and "2,000 words" not in spec


def test_schema_restricts_label_to_titles_plus_other():
    enum = matcher.schema(TITLES)["properties"]["label"]["enum"]
    assert enum == ["Module Content", "Essay components", "Other"]


def test_prompt_contains_question_titles_and_no_user_input():
    messages = matcher.build_messages(CONTEXT, TITLES, "How long is the essay?")
    text = messages[-1]["content"]
    assert "How long is the essay?" in text and '"Essay components"' in text
    assert "2,000 words" not in text


def test_parse_accepts_valid_label_and_rejects_others():
    assert matcher.parse('{"label": "Other"}', TITLES) == "Other"
    with pytest.raises(matcher.InvalidLabel):
        matcher.parse('{"label": "Weekly topics"}', TITLES)


def test_cohen_kappa_perfect_chance_and_known_value():
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1.0
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
    # observed 0.8, expected 0.5 -> (0.8 - 0.5) / 0.5 = 0.6
    left = ["a"] * 5 + ["b"] * 5
    right = ["a"] * 4 + ["b"] + ["a"] + ["b"] * 4
    assert cohen_kappa(left, right) == pytest.approx(0.6)


def test_cohen_kappa_rejects_unequal_lengths():
    with pytest.raises(ValueError):
        cohen_kappa(["a"], ["a", "b"])
