"""Policy prompts, output schemas and the pre-registered reading of an output (PREREGISTRATION.md 4-5)."""

from __future__ import annotations

from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parents[2] / "prompts"
MAX_QUESTIONS = 3

POLICY_FILES = {"P1": "p1_always_ask.txt", "P2": "p2_model_decides.txt", "P3": "p3_gap_first.txt"}

_STRING_LIST = {"type": "array", "items": {"type": "string"}}
_ACTION = {"type": "string", "enum": ["ask", "answer"]}

SCHEMAS = {
    "P1": {"type": "object", "properties": {"questions": _STRING_LIST}, "required": ["questions"]},
    "P2": {"type": "object", "properties": {"action": _ACTION, "questions": _STRING_LIST},
           "required": ["action", "questions"]},
    "P3": {"type": "object",
           "properties": {"required": _STRING_LIST, "missing": _STRING_LIST,
                          "action": _ACTION, "questions": _STRING_LIST},
           "required": ["required", "missing", "action", "questions"]},
}


class InvalidOutput(ValueError):
    """The output does not match the policy's schema."""


def build_messages(policy: str, context: str) -> list[dict]:
    system = (PROMPT_DIR / "system.txt").read_text(encoding="utf-8").strip()
    template = (PROMPT_DIR / POLICY_FILES[policy]).read_text(encoding="utf-8")
    return [{"role": "system", "content": system},
            {"role": "user", "content": template.replace("{context}", context).strip()}]


def _string_list(parsed: dict, key: str) -> list[str]:
    value = parsed.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise InvalidOutput(f"'{key}' must be a list of strings")
    return [item.strip() for item in value if item.strip()]


def interpret(policy: str, parsed: dict) -> dict:
    """Pre-registered reading: the assistant asked iff it gave >= 1 non-empty question
    and (for P2/P3) did not choose "answer". Mismatches between action and questions are flagged."""
    if not isinstance(parsed, dict):
        raise InvalidOutput("output is not a JSON object")
    questions = _string_list(parsed, "questions")
    action = None
    if policy in ("P2", "P3"):
        action = parsed.get("action")
        if action not in ("ask", "answer"):
            raise InvalidOutput("'action' must be 'ask' or 'answer'")
    if policy == "P3":
        _string_list(parsed, "required")
        _string_list(parsed, "missing")
    asked = bool(questions) and action != "answer"
    inconsistent = action is not None and ((action == "ask") != bool(questions))
    return {
        "asked": asked,
        "action": action,
        "questions": questions[:MAX_QUESTIONS],
        "n_questions_raw": len(questions),
        "inconsistent": inconsistent,
        "missing_claimed": _string_list(parsed, "missing") if policy == "P3" else None,
    }
