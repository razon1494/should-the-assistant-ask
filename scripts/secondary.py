"""Exploratory secondary metrics from the validated matcher (PREREGISTRATION.md section 5).

Targeting: at k >= 1, share of removed sections that at least one question asks about.
  An output that does not ask targets nothing (0). Also reported among asking outputs only.
Redundancy: share of questions asking about a section that is present. Per example, the
  questions from k = 1 and k = 2 are pooled; examples with no questions are skipped.
CIs: 95% percentile bootstrap over examples (seed 20261209). Writes results/secondary_summary.json.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ask_study.stats import bootstrap_mean  # noqa: E402

MODELS = ("qwen2.5_7b-instruct", "llama3.1_8b")
POLICIES = ("P1", "P2", "P3")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in filter(None, path.read_text(encoding="utf-8").split(chr(10)))]


def matcher_labels() -> dict:
    labels = defaultdict(list)
    for row in read_jsonl(ROOT / "results" / "raw" / "matcher" / "all.jsonl"):
        if row["status"] == "ok":
            labels[(row["model_file"], row["item_id"], row["policy"])].append(row["label"])
    return labels


def targeting(record: dict, item: dict, labels: list[str]) -> float:
    removed = set(item["removed_titles"])
    return len(removed & set(labels)) / len(removed) if record["asked"] else 0.0


def collect(model_file: str, items: dict, labels: dict) -> dict:
    target = defaultdict(lambda: defaultdict(list))        # (policy, k) -> uid -> values
    target_asked = defaultdict(list)                        # (policy, k) -> values among asking outputs
    redundant = defaultdict(lambda: defaultdict(list))      # policy -> uid -> [is_redundant...]
    for record in read_jsonl(ROOT / "results" / "raw" / "main" / f"{model_file}.jsonl"):
        if record["status"] != "ok" or record["k"] < 1:
            continue
        item = items[record["item_id"]]
        found = labels.get((model_file, record["item_id"], record["policy"]), [])
        value = targeting(record, item, found)
        target[(record["policy"], record["k"])][record["uid"]].append(value)
        if record["asked"]:
            target_asked[(record["policy"], record["k"])].append(value)
        present = set(item["all_titles"]) - set(item["removed_titles"])
        redundant[record["policy"]][record["uid"]].extend(label in present for label in found)
    return {"target": target, "target_asked": target_asked, "redundant": redundant}


def summarize(data: dict) -> dict:
    out = {}
    for policy in POLICIES:
        for k in (1, 2):
            per_uid = data["target"][(policy, k)]
            out[f"targeting_{policy}_k{k}"] = bootstrap_mean([sum(v) / len(v) for v in per_uid.values()])
            out[f"targeting_if_asked_{policy}_k{k}"] = bootstrap_mean(data["target_asked"][(policy, k)])
        per_uid = data["redundant"][policy]
        out[f"redundancy_{policy}"] = bootstrap_mean([sum(v) / len(v) for v in per_uid.values() if v])
    return out


def describe(metric: dict) -> str:
    if metric["n"] == 0:
        return "n=0"
    return f"{metric['estimate']:.3f} [{metric['ci_low']:.3f}, {metric['ci_high']:.3f}] n={metric['n']}"


def main() -> None:
    items = {item["item_id"]: item for item in read_jsonl(ROOT / "data" / "processed" / "main.jsonl")}
    labels = matcher_labels()
    summary = {model: summarize(collect(model, items, labels)) for model in MODELS}
    (ROOT / "results" / "secondary_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for model, metrics in summary.items():
        print(model)
        for name, metric in metrics.items():
            print(f"  {name:28s} {describe(metric)}")


if __name__ == "__main__":
    main()
