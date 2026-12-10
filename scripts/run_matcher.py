"""Label questions with the automatic matcher (PREREGISTRATION.md section 5).

Usage:
  python scripts/run_matcher.py --target audit   # the 60 Part A audit questions (validation)
  python scripts/run_matcher.py --target all     # every question at k >= 1, both models

Resumable: finished labels stay in the output file.
"""

import argparse
import json
import sys
import time
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ask_study import matcher  # noqa: E402
from run_policies import CTX_SMALL, MAX_ATTEMPTS, call_model  # noqa: E402

MATCHER_MODEL = "llama3.1:8b"
POLICY_MODELS = ("qwen2.5_7b-instruct", "llama3.1_8b")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in filter(None, path.read_text(encoding="utf-8").split(chr(10)))]


def label_question(context: str, titles: list[str], question: str) -> dict:
    messages = matcher.build_messages(context, titles, question)
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        started = time.time()
        try:
            text = call_model(MATCHER_MODEL, messages, matcher.schema(titles), CTX_SMALL)["message"]["content"]
            return {"status": "ok", "attempts": attempt, "label": matcher.parse(text, titles),
                    "seconds": round(time.time() - started, 2)}
        except (json.JSONDecodeError, matcher.InvalidLabel, urllib.error.URLError, TimeoutError, KeyError) as error:
            last_error = f"{type(error).__name__}: {error}"
    return {"status": "failed", "attempts": MAX_ATTEMPTS, "label": None, "error": last_error}


def audit_jobs(records: dict) -> list[dict]:
    key = json.loads((ROOT / "audit" / "key_DO_NOT_OPEN.json").read_text(encoding="utf-8"))
    jobs = []
    for audit_id, entry in sorted(key.items()):
        if not audit_id.startswith("A"):
            continue
        model_file = entry["model"].replace(":", "_")
        record = records[(model_file, entry["item_id"], entry["policy"])]
        jobs.append({"job_id": audit_id, "model_file": model_file, "item_id": entry["item_id"],
                     "policy": entry["policy"], "question_index": entry["question_index"],
                     "question": record["questions"][entry["question_index"]]})
    return jobs


def all_jobs(records: dict) -> list[dict]:
    jobs = []
    for (model_file, item_id, policy), record in sorted(records.items()):
        if record["k"] < 1 or not record["asked"]:
            continue
        for index, question in enumerate(record["questions"]):
            jobs.append({"job_id": f"{model_file}|{item_id}|{policy}|{index}", "model_file": model_file,
                         "item_id": item_id, "policy": policy, "question_index": index, "question": question})
    return jobs


def load_records() -> dict:
    records = {}
    for model_file in POLICY_MODELS:
        for record in read_jsonl(ROOT / "results" / "raw" / "main" / f"{model_file}.jsonl"):
            if record["status"] == "ok":
                records[(model_file, record["item_id"], record["policy"])] = record
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["audit", "all"], required=True)
    target = parser.parse_args().target
    items = {item["item_id"]: item for item in read_jsonl(ROOT / "data" / "processed" / "main.jsonl")}
    records = load_records()
    jobs = audit_jobs(records) if target == "audit" else all_jobs(records)
    out_path = ROOT / "results" / ("matcher" if target == "audit" else "raw/matcher") / f"{target}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {row["job_id"] for row in read_jsonl(out_path)} if out_path.exists() else set()
    todo = [job for job in jobs if job["job_id"] not in done]
    print(f"matcher {target}: {len(done)} done, {len(todo)} to run", flush=True)
    with open(out_path, "a", encoding="utf-8") as sink:
        for index, job in enumerate(todo, 1):
            item = items[job["item_id"]]
            result = label_question(item["context"], item["all_titles"], job["question"])
            sink.write(json.dumps({**job, **result}, ensure_ascii=False) + "\n")
            sink.flush()
            if index % 100 == 0 or result["status"] != "ok":
                print(f"[{index}/{len(todo)}] {job['job_id']} {result['status']}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
