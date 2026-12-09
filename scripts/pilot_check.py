"""Pipeline health for the pilot (PREREGISTRATION.md section 9). Deliberately prints no ask rates.

Usage: python scripts/pilot_check.py
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAIL_LIMIT = 0.10   # stop rule 2: more than 10% failed calls after one registered fix


def main() -> None:
    for path in sorted((ROOT / "results" / "raw" / "pilot").glob("*.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").split(chr(10)) if line]
        ok = [r for r in rows if r["status"] == "ok"]
        failed = len(rows) - len(ok)
        seconds = sorted(r["seconds"] for r in ok)
        print(f"== {path.stem}: {len(rows)} calls")
        print(f"   failed: {failed} ({failed / max(len(rows), 1):.1%}; stop rule at {FAIL_LIMIT:.0%})")
        print(f"   retried: {sum(r['attempts'] > 1 for r in ok)}; at 16k context: {sum(r['num_ctx'] > 8192 for r in ok)}")
        print(f"   inconsistent action/questions: {sum(r['inconsistent'] for r in ok)}")
        print(f"   more than 3 questions: {sum(r['n_questions_raw'] > 3 for r in ok)}")
        if seconds:
            print(f"   seconds per call: median {seconds[len(seconds) // 2]}, max {seconds[-1]}")
        print(f"   errors: {Counter(r.get('error', '')[:60] for r in rows if r['status'] != 'ok')}")


if __name__ == "__main__":
    main()
