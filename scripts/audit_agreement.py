"""Matcher validation and audit summary (PREREGISTRATION.md sections 5 and 7).

Kappa is computed between Arif's `target` label and the matcher label on the 60 Part A
questions. If kappa < 0.6, targeting and redundancy are reported from the manual sample only.
Writes results/audit_summary.json.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ask_study.stats import cohen_kappa  # noqa: E402

KAPPA_THRESHOLD = 0.6
SHEET_OTHER, OTHER = "Other / none of these", "Other"


def read_labels() -> dict:
    with open(ROOT / "audit" / "audit_labels.csv", encoding="utf-8") as handle:
        return {row["id"]: row for row in csv.DictReader(handle)}


def read_matcher() -> dict:
    lines = (ROOT / "results" / "matcher" / "audit.jsonl").read_text(encoding="utf-8").split(chr(10))
    return {row["job_id"]: row for row in map(json.loads, filter(None, lines))}


def manual_target(row: dict) -> str:
    return OTHER if row["target"] == SHEET_OTHER else row["target"]


def three_way(row: dict) -> str:
    return "already provided" if row["already_provided"] == "yes" else manual_target(row)


def targeting_class(label: str, removed: list[str]) -> str:
    if label == OTHER:
        return "other"
    return "removed section" if label in removed else "present section"


def agreement(labels: dict, matched: dict) -> dict:
    ids = sorted(i for i in labels if i.startswith("A") and matched.get(i, {}).get("status") == "ok")
    manual = [manual_target(labels[i]) for i in ids]
    auto = [matched[i]["label"] for i in ids]
    kappa = cohen_kappa(manual, auto)
    return {"n": len(ids), "raw_agreement": sum(a == b for a, b in zip(manual, auto)) / len(ids),
            "kappa": kappa, "matcher_usable": kappa >= KAPPA_THRESHOLD,
            "disagreements": [{"id": i, "manual": m, "matcher": a} for i, m, a in zip(ids, manual, auto) if m != a]}


def manual_breakdown(labels: dict, key: dict) -> dict:
    groups = {}
    for audit_id, entry in key.items():
        if not audit_id.startswith("A"):
            continue
        group = f"{entry['model']} {entry['policy']}"
        cls = targeting_class(manual_target(labels[audit_id]), entry["removed_titles"])
        groups.setdefault(group, Counter())[cls] += 1
    return {group: dict(counts) for group, counts in sorted(groups.items())}


def main() -> None:
    labels, matched = read_labels(), read_matcher()
    key = json.loads((ROOT / "audit" / "key_DO_NOT_OPEN.json").read_text(encoding="utf-8"))
    part_a = [labels[i] for i in labels if i.startswith("A")]
    summary = {
        "matcher_validation": agreement(labels, matched),
        "part_a_three_way_label_classes": dict(Counter(
            "already provided" if three_way(r) == "already provided" else
            ("other" if three_way(r) == OTHER else "a section") for r in part_a)),
        "part_a_manual_targeting_by_model_policy": manual_breakdown(labels, key),
        "part_b_k0_labels": dict(Counter(labels[i]["k0_label"] for i in labels if i.startswith("B"))),
    }
    (ROOT / "results" / "audit_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
