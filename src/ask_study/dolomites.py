"""DOLOMITES parsing, eligibility, sampling and masking (PREREGISTRATION.md sections 3-4).

Every rule here is judged on parse success and input text only, never on model outputs.
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path
from typing import NamedTuple

SEED = 20261209
MIN_MASKABLE_CHARS = 40   # a section must be this long to be removable
MIN_SECTIONS = 3          # so something is still provided at k = 2
MAX_K = 2
N_PILOT_TASKS = 10

SPEC_BULLET_RE = re.compile(r"(?:^|\s)\*\s+")
OPTIONAL_RE = re.compile(r"\b(optional|optionally|if applicable|if any|if available|if relevant|if needed)\b", re.I)


class Section(NamedTuple):
    title: str
    content: str
    optional: bool = False   # the spec marks this section optional, so it is never masked


def spec_entries(task_input_spec: str) -> list[tuple[str, str]]:
    """(title, description) pairs from a task's `* title: description` input specification."""
    parts = [part for part in SPEC_BULLET_RE.split(task_input_spec) if part.strip()]
    return [tuple(piece.strip() for piece in part.split(":", 1)) for part in parts if ":" in part]


def spec_titles(task_input_spec: str) -> list[str]:
    return [title for title, _ in spec_entries(task_input_spec)]


def optional_titles(task_input_spec: str) -> set[str]:
    return {title for title, description in spec_entries(task_input_spec) if OPTIONAL_RE.search(description)}


def _find_header(text: str, title: str) -> re.Match | None:
    escaped = re.escape(title)
    patterns = (
        r"\*\*\s*" + escaped + r"\s*:?\s*\*\*\s*:?",           # **Title:** or **Title**:
        r"(?m)^\s*[*-]\s*" + escaped + r"\s*:",                 # * Title:
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match
    return None


def parse_sections(example_input: str, titles: list[str]) -> list[Section] | None:
    """Split an example's input into the spec's sections; None if any header is missing or out of order."""
    hits = []
    for title in titles:
        match = _find_header(example_input, title)
        if match is None:
            return None
        hits.append((match.start(), match.end(), title))
    if [hit[2] for hit in sorted(hits)] != titles:
        return None
    sections = []
    for index, (_, end, title) in enumerate(hits):
        stop = hits[index + 1][0] if index + 1 < len(hits) else len(example_input)
        sections.append(Section(title, example_input[end:stop].strip()))
    return sections


def maskable_indices(sections: list[Section]) -> list[int]:
    return [i for i, section in enumerate(sections)
            if len(section.content) >= MIN_MASKABLE_CHARS and not section.optional]


def is_eligible(sections: list[Section] | None) -> bool:
    if sections is None or len(sections) < MIN_SECTIONS:
        return False
    if any(not section.content for section in sections):
        return False
    return len(maskable_indices(sections)) >= MAX_K


def load_examples(raw_dir: Path) -> list[dict]:
    """Dev and test inputs; ids are prefixed with the split because ids may repeat across files."""
    files = {"dev": "dolomites_examples.dev.public.jsonl", "test": "dolomites_examples.test.noreference.jsonl"}
    examples = []
    for split, name in files.items():
        with open(raw_dir / name, encoding="utf-8") as handle:
            for line in handle:
                row = json.loads(line)
                examples.append({"uid": f"{split}:{row['example_id']}", "split": split,
                                 "task": row["task"], "example_input": row["example_input"]})
    return examples


def eligible_by_task(examples: list[dict]) -> dict[str, list[tuple[dict, list[Section]]]]:
    grouped: dict[str, list[tuple[dict, list[Section]]]] = {}
    for example in examples:
        spec = example["task"]["task_input"]
        sections = parse_sections(example["example_input"], spec_titles(spec))
        if sections is not None:
            optional = optional_titles(spec)
            sections = [s._replace(optional=s.title in optional) for s in sections]
        if is_eligible(sections):
            grouped.setdefault(example["task"]["task_id"], []).append((example, sections))
    return grouped


def split_tasks(task_ids: list[str], seed: int = SEED) -> tuple[list[str], list[str]]:
    """(pilot, main): pilot tasks are drawn first and never appear in the main sample."""
    ordered = sorted(task_ids)
    pilot = sorted(random.Random(seed).sample(ordered, N_PILOT_TASKS))
    main = [task for task in ordered if task not in set(pilot)]
    return pilot, main


def choose_example(candidates: list[tuple[dict, list[Section]]], task_id: str, seed: int = SEED):
    ordered = sorted(candidates, key=lambda pair: pair[0]["uid"])
    return random.Random(f"{seed}-{task_id}").choice(ordered)


def mask_order(sections: list[Section], uid: str, seed: int = SEED) -> list[int]:
    """The k = 1 section, then the extra k = 2 section (nested masking)."""
    return random.Random(f"{seed}-{uid}").sample(maskable_indices(sections), MAX_K)


def render_input(sections: list[Section], removed: set[int]) -> str:
    """Kept sections in one uniform format, so formatting never reveals what was removed."""
    return "\n\n".join(f"**{s.title}:**\n{s.content}" for i, s in enumerate(sections) if i not in removed)


def render_context(task: dict, provided_input: str) -> str:
    return (
        f"TASK OBJECTIVE:\n{task['task_objective'].strip()}\n\n"
        f"PROCEDURE:\n{task['task_procedure'].strip()}\n\n"
        f"REQUIRED INPUT SECTIONS (from the task specification):\n{task['task_input'].strip()}\n\n"
        f"EXPECTED OUTPUT SECTIONS:\n{task['task_output'].strip()}\n\n"
        f"INPUT PROVIDED BY THE USER:\n{provided_input}"
    )


def build_items(example: dict, sections: list[Section]) -> list[dict]:
    """One item per k in {0, 1, 2} for a chosen example."""
    order = mask_order(sections, example["uid"])
    items = []
    for k in range(MAX_K + 1):
        removed = set(order[:k])
        items.append({
            "item_id": f"{example['uid']}|k{k}",
            "uid": example["uid"],
            "task_id": example["task"]["task_id"],
            "field": example["task"]["field"],
            "k": k,
            "all_titles": [s.title for s in sections],
            "removed_titles": [sections[i].title for i in order[:k]],
            "context": render_context(example["task"], render_input(sections, removed)),
        })
    return items
