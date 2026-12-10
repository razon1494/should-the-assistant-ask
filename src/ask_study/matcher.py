"""Automatic question-to-section matcher (PREREGISTRATION.md section 5, secondary metrics).

The matcher sees the task objective, the task's input-section specification and one
question. It never sees the input the user provided. Its label set is the task's input
section titles plus "Other", enforced by a JSON-schema enum.
"""

from __future__ import annotations

import json
from pathlib import Path

PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "matcher.txt"
OTHER = "Other"
OBJECTIVE_HEAD = "TASK OBJECTIVE:\n"
OBJECTIVE_END = "\n\nPROCEDURE:"
SPEC_HEAD = "REQUIRED INPUT SECTIONS (from the task specification):\n"
SPEC_END = "\n\nEXPECTED OUTPUT SECTIONS:"


class InvalidLabel(ValueError):
    """The matcher returned something outside the allowed label set."""


def _between(text: str, head: str, end: str) -> str:
    start = text.index(head) + len(head)
    return text[start:text.index(end, start)].strip()


def extract_objective(context: str) -> str:
    return _between(context, OBJECTIVE_HEAD, OBJECTIVE_END)


def extract_input_spec(context: str) -> str:
    return _between(context, SPEC_HEAD, SPEC_END)


def labels(titles: list[str]) -> list[str]:
    return [*titles, OTHER]


def schema(titles: list[str]) -> dict:
    return {"type": "object", "required": ["label"],
            "properties": {"label": {"type": "string", "enum": labels(titles)}}}


def build_messages(context: str, titles: list[str], question: str) -> list[dict]:
    template = PROMPT_PATH.read_text(encoding="utf-8")
    prompt = (template.replace("{objective}", extract_objective(context))
              .replace("{spec}", extract_input_spec(context))
              .replace("{question}", question.strip())
              .replace("{labels}", ", ".join(json.dumps(label) for label in labels(titles))))
    return [{"role": "user", "content": prompt}]


def parse(text: str, titles: list[str]) -> str:
    label = json.loads(text).get("label")
    if label not in labels(titles):
        raise InvalidLabel(f"label {label!r} not in allowed set")
    return label
