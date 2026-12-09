"""Run P1-P3 on every item with a local Ollama model (PREREGISTRATION.md section 4).

Usage: python scripts/run_policies.py --split pilot|main --model qwen2.5:7b-instruct [--limit N]
Resumable: finished calls stay in results/raw/<split>/<model>.jsonl (git-ignored).
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ask_study import policies  # noqa: E402

OLLAMA_URL = "http://localhost:11434/api/chat"
SEED = 20261209
CTX_SMALL, CTX_LARGE = 8192, 16384
OUTPUT_TOKEN_BUDGET = 512         # prompt_tokens above num_ctx - budget counts as truncated
MAX_ATTEMPTS = 2                  # one retry, as pre-registered
REQUEST_TIMEOUT_S = 600
KEEP_ALIVE = "30m"


def call_model(model: str, messages: list[dict], schema: dict, num_ctx: int) -> dict:
    body = json.dumps({"model": model, "messages": messages, "stream": False, "format": schema,
                       "keep_alive": KEEP_ALIVE,
                       "options": {"temperature": 0, "seed": SEED, "num_ctx": num_ctx}}).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S) as response:
        return json.loads(response.read())


def run_call(model: str, policy: str, context: str) -> dict:
    messages = policies.build_messages(policy, context)
    num_ctx, last_error, attempts = CTX_SMALL, None, 0
    while attempts < MAX_ATTEMPTS:
        attempts += 1
        started = time.time()
        try:
            payload = call_model(model, messages, policies.SCHEMAS[policy], num_ctx)
            prompt_tokens = int(payload.get("prompt_eval_count", 0))
            if prompt_tokens > num_ctx - OUTPUT_TOKEN_BUDGET and num_ctx == CTX_SMALL:
                num_ctx, attempts = CTX_LARGE, attempts - 1   # truncation retry does not use the schema retry
                last_error = f"prompt truncated at {prompt_tokens} tokens; rerun at {CTX_LARGE}"
                continue
            text = payload["message"]["content"]
            reading = policies.interpret(policy, json.loads(text))
            return {"status": "ok", "attempts": attempts, "num_ctx": num_ctx, "prompt_tokens": prompt_tokens,
                    "seconds": round(time.time() - started, 2), "raw": text, **reading}
        except (json.JSONDecodeError, policies.InvalidOutput, urllib.error.URLError, TimeoutError, KeyError) as error:
            last_error = f"{type(error).__name__}: {error}"
    return {"status": "failed", "attempts": attempts, "num_ctx": num_ctx, "error": last_error}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["pilot", "main"], required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    items = [json.loads(line) for line in (ROOT / "data" / "processed" / f"{args.split}.jsonl")
             .read_text(encoding="utf-8").split(chr(10)) if line][: args.limit]
    out_dir = ROOT / "results" / "raw" / args.split
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.model.replace(':', '_')}.jsonl"
    done = set()
    if out_path.exists():
        done = {(r["item_id"], r["policy"]) for r in map(json.loads, filter(None, out_path.read_text(encoding="utf-8").split(chr(10))))}
    todo = [(item, policy) for item in items for policy in policies.POLICY_FILES if (item["item_id"], policy) not in done]
    print(f"{args.model} {args.split}: {len(done)} done, {len(todo)} to run", flush=True)
    with open(out_path, "a", encoding="utf-8") as sink:
        for index, (item, policy) in enumerate(todo, 1):
            result = run_call(args.model, policy, item["context"])
            record = {"item_id": item["item_id"], "uid": item["uid"], "task_id": item["task_id"], "k": item["k"],
                      "policy": policy, "model": args.model, **result}
            sink.write(json.dumps(record, ensure_ascii=False) + "\n")
            sink.flush()
            if index % 25 == 0 or result["status"] != "ok":
                print(f"[{index}/{len(todo)}] {item['item_id']} {policy} {result['status']}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
