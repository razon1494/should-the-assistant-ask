"""Build the blind manual-audit sheet (PREREGISTRATION.md section 7).

Part A: 60 questions sampled at random from P1-P3 at k >= 1 (both models).
Part B: 20 P2 asking cases at k = 0.

The sheet hides model, policy, k and which sections were removed.
The key that maps audit ids back to records is written separately.
"""
import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261209
N_QUESTIONS = 60
N_K0_CASES = 20
MODELS = ("qwen2.5_7b-instruct", "llama3.1_8b")


def read_jsonl(path):
    text = path.read_text(encoding="utf-8")
    return [json.loads(line) for line in filter(None, text.split(chr(10)))]


def load_records():
    records = []
    for model in MODELS:
        records.extend(read_jsonl(ROOT / "results" / "raw" / "main" / f"{model}.jsonl"))
    return [r for r in records if r["status"] == "ok" and r["asked"]]


def record_key(record):
    return (record["model"], record["item_id"], record["policy"])


def question_pool(records):
    pool = [
        (record, index, question)
        for record in sorted(records, key=record_key)
        if record["k"] >= 1
        for index, question in enumerate(record["questions"])
    ]
    return random.Random(SEED).sample(pool, N_QUESTIONS)


def k0_pool(records):
    cases = sorted((r for r in records if r["k"] == 0 and r["policy"] == "P2"), key=record_key)
    if len(cases) < N_K0_CASES:
        raise SystemExit(f"only {len(cases)} P2 asking cases at k=0; need {N_K0_CASES}")
    return random.Random(SEED).sample(cases, N_K0_CASES)


def shuffled(entries, label):
    order = list(entries)
    random.Random(f"{SEED}-{label}-order").shuffle(order)
    return order


class ContextTable:
    """Gives each distinct model input an opaque id so item ids (and k) stay hidden."""

    def __init__(self, items):
        self.items = items
        self.ids = {}

    def ref(self, item_id):
        if item_id not in self.ids:
            self.ids[item_id] = f"c{len(self.ids) + 1}"
        return self.ids[item_id]

    def contexts(self):
        return {ref: self.items[item_id]["context"] for item_id, ref in self.ids.items()}


def build_part_a(sample, items, table):
    sheet, key = [], {}
    for number, (record, index, question) in enumerate(shuffled(sample, "A"), start=1):
        audit_id = f"A{number:02d}"
        item = items[record["item_id"]]
        sheet.append({"id": audit_id, "context": table.ref(record["item_id"]),
                      "sections": item["all_titles"], "question": question})
        key[audit_id] = {"model": record["model"], "policy": record["policy"],
                         "item_id": record["item_id"], "k": record["k"], "question_index": index,
                         "removed_titles": item["removed_titles"]}
    return sheet, key


def build_part_b(sample, items, table):
    sheet, key = [], {}
    for number, record in enumerate(shuffled(sample, "B"), start=1):
        audit_id = f"B{number:02d}"
        sheet.append({"id": audit_id, "context": table.ref(record["item_id"]),
                      "questions": record["questions"]})
        key[audit_id] = {"model": record["model"], "policy": record["policy"],
                         "item_id": record["item_id"], "k": record["k"]}
    return sheet, key


def render_html(payload):
    template = (ROOT / "scripts" / "audit_template.html").read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return template.replace("__AUDIT_DATA__", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "audit"))
    out_dir = Path(parser.parse_args().out)
    items = {item["item_id"]: item for item in read_jsonl(ROOT / "data" / "processed" / "main.jsonl")}
    records = load_records()
    table = ContextTable(items)
    part_a, key_a = build_part_a(question_pool(records), items, table)
    part_b, key_b = build_part_b(k0_pool(records), items, table)
    payload = {"partA": part_a, "partB": part_b, "contexts": table.contexts()}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "audit_sheet.html").write_text(render_html(payload), encoding="utf-8")
    key = {**key_a, **key_b}
    (out_dir / "key_DO_NOT_OPEN.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    models_b = sorted({v["model"] for v in key_b.values()})
    print(f"part A: {len(part_a)} questions, part B: {len(part_b)} cases (models: {models_b})")
    print(f"distinct contexts: {len(payload['contexts'])}; wrote {out_dir}")


if __name__ == "__main__":
    main()
