"""Build pilot and main items from the raw DOLOMITES files (PREREGISTRATION.md section 3).

Usage: python scripts/build_items.py
Writes data/processed/{pilot,main}.jsonl (git-ignored) and prints the counts reported in data/SOURCE.md.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ask_study import dolomites as d  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"


def write(name: str, task_ids: list[str], grouped: dict) -> list[dict]:
    items = []
    for task_id in task_ids:
        example, sections = d.choose_example(grouped[task_id], task_id)
        items.extend(d.build_items(example, sections))
    with open(OUT / f"{name}.jsonl", "w", encoding="utf-8") as sink:
        for item in items:
            sink.write(json.dumps(item, ensure_ascii=False) + "\n")
    return items


def main() -> None:
    examples = d.load_examples(RAW)
    grouped = d.eligible_by_task(examples)
    pilot, main_tasks = d.split_tasks(list(grouped))
    OUT.mkdir(parents=True, exist_ok=True)
    main_items = write("main", main_tasks, grouped)
    pilot_items = write("pilot", pilot, grouped)
    print(f"examples read: {len(examples)} ({Counter(e['split'] for e in examples)})")
    print(f"eligible tasks: {len(grouped)}; pilot tasks: {len(pilot)}; main tasks: {len(main_tasks)}")
    print(f"items: main {len(main_items)}, pilot {len(pilot_items)}")
    chosen = [i for i in main_items if i["k"] == 0]
    print("main examples by split:", dict(Counter(i["uid"].split(":")[0] for i in chosen)))
    print("main examples by field (top 8):", Counter(i["field"] for i in chosen).most_common(8))
    print("sections per main example:", sorted(Counter(len(i["all_titles"]) for i in chosen).items()))


if __name__ == "__main__":
    main()
