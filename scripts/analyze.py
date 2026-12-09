"""Confirmatory analysis H1-H3 and descriptive ask rates (PREREGISTRATION.md sections 2, 5, 6).

Usage: python scripts/analyze.py --model qwen2.5:7b-instruct
Writes results/summary_<model>.json.
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ask_study.stats import bootstrap_mean  # noqa: E402

H1_FLOOR, H2_DROP, H2_MARGIN = 0.10, -0.10, -0.05


def load(model: str) -> dict:
    """asked[(uid, policy, k)] -> bool, for successful calls only."""
    path = ROOT / "results" / "raw" / "main" / f"{model.replace(':', '_')}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").split(chr(10)) if line]
    return {(r["uid"], r["policy"], r["k"]): r["asked"] for r in rows if r["status"] == "ok"}, rows


def per_example(asked: dict, needed: list[tuple[str, int]], value) -> list[float]:
    """One value per example that has every needed (policy, k) call (pairwise deletion)."""
    uids = {uid for uid, _, _ in asked}
    return [value(uid) for uid in sorted(uids) if all((uid, p, k) in asked for p, k in needed)]


def analyze(asked: dict) -> dict:
    a = lambda uid, p, k: float(asked[(uid, p, k)])  # noqa: E731
    h1 = bootstrap_mean(per_example(asked, [("P2", 0)], lambda u: a(u, "P2", 0)))
    h2a = bootstrap_mean(per_example(asked, [("P2", 0), ("P3", 0)], lambda u: a(u, "P3", 0) - a(u, "P2", 0)))
    needed_b = [(p, k) for p in ("P2", "P3") for k in (1, 2)]
    h2b = bootstrap_mean(per_example(asked, needed_b, lambda u: (a(u, "P3", 1) + a(u, "P3", 2)
                                                               - a(u, "P2", 1) - a(u, "P2", 2)) / 2))
    h3 = bootstrap_mean(per_example(asked, [("P2", 0), ("P2", 2)], lambda u: a(u, "P2", 2) - a(u, "P2", 0)))
    rates = {f"{p}_k{k}": bootstrap_mean(per_example(asked, [(p, k)], lambda u, p=p, k=k: a(u, p, k)))
             for p in ("P1", "P2", "P3") for k in (0, 1, 2)}
    return {
        "H1": {**h1, "supported": h1["ci_low"] is not None and h1["ci_low"] >= H1_FLOOR},
        "H2a_drop_at_k0": {**h2a, "met": h2a["estimate"] is not None and h2a["estimate"] <= H2_DROP and h2a["ci_high"] < 0},
        "H2b_noninferior_at_k_ge_1": {**h2b, "met": h2b["ci_low"] is not None and h2b["ci_low"] > H2_MARGIN},
        "H3": {**h3, "supported": h3["ci_low"] is not None and (h3["ci_low"] > 0 or h3["ci_high"] < 0) and h3["estimate"] > 0},
        "ask_rates": rates,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    asked, rows = load(args.model)
    result = analyze(asked)
    result["H2"] = {"supported": result["H2a_drop_at_k0"]["met"] and result["H2b_noninferior_at_k_ge_1"]["met"]}
    failed = sum(r["status"] != "ok" for r in rows)
    result["calls"] = {"total": len(rows), "failed": failed,
                       "inconsistent": sum(r.get("inconsistent", False) for r in rows if r["status"] == "ok")}
    out = ROOT / "results" / f"summary_{args.model.replace(':', '_')}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    for key, value in result.items():
        print(key, json.dumps(value) if key != "ask_rates" else "")
    for key, value in result["ask_rates"].items():
        print(f"  {key}: {value['estimate']:.3f} [{value['ci_low']:.3f}, {value['ci_high']:.3f}] n={value['n']}")


if __name__ == "__main__":
    main()
