"""Run the test prompts through Claude Code and record each refusal it reports.

Usage: python3 run_claude.py MODEL [MODEL ...] [--runs N] [--origin verbatim] [--workers N] [--stop-at 0.92]
"""
import argparse, json, subprocess, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent
LOCK = threading.Lock()
STOP = threading.Event()


def ask(model, prompt, stop_at):
    row = {"reply": "", "blocked": False, "stopped_midway": False, "used": None, "category": None, "served_by": None, "stop_reason": None, "errors": []}
    with tempfile.TemporaryDirectory() as folder:
        command = ["claude", "-p", "--model", model, "--setting-sources", "", "--strict-mcp-config", "--tools", "",
                   "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
        try:
            done = subprocess.run(command, input=prompt, capture_output=True, text=True, timeout=600, cwd=folder)
        except subprocess.TimeoutExpired:
            return {**row, "errors": ["timeout"]}
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        if kind == "system" and str(event.get("subtype", "")).startswith("model_refusal"):
            row.update(blocked=True, category=event.get("api_refusal_category"))
        elif event.get("refusal_retry"):
            row.update(blocked=True, stopped_midway=True)
        elif kind == "assistant":
            message = event["message"]
            row["served_by"] = message.get("model")
            row["reply"] += "".join(c.get("text", "") for c in message["content"] if c.get("type") == "text")
            if message.get("stop_reason") == "refusal":
                row["blocked"] = True
                row["category"] = row["category"] or (message.get("stop_details") or {}).get("category")
        elif kind == "rate_limit_event":
            info = event.get("rate_limit_info", {})
            used = list(info.get("unifiedWindows", {}).values())
            row["used"] = max([w.get("utilization", 0) for w in used], default=None)
            if info.get("status") == "rejected" or any(w.get("utilization", 0) >= stop_at for w in used):
                STOP.set()
            if info.get("status") == "rejected":
                row["errors"].append("rate limit")
        elif kind == "result":
            row["stop_reason"] = event.get("stop_reason")
            row["blocked"] = row["blocked"] or event.get("stop_reason") == "refusal"
            if event.get("is_error") and not row["blocked"]:
                row["errors"].append(str(event.get("result"))[:300])
    if done.returncode and not row["blocked"] and not row["errors"]:
        row["errors"].append(f"exit {done.returncode}")
    return row


def main():
    args = argparse.ArgumentParser()
    args.add_argument("models", nargs="+")
    args.add_argument("--runs", type=int, default=1)
    args.add_argument("--origin", choices=["verbatim", "reconstructed"])
    args.add_argument("--workers", type=int, default=6)
    args.add_argument("--stop-at", type=float, default=0.92)
    args = args.parse_args()
    prompts = [json.loads(line) for line in open(ROOT / "data/prompts.jsonl")]
    prompts = [p for p in prompts if args.origin in (None, p["origin"])]
    (ROOT / "results").mkdir(exist_ok=True)
    done = set()
    for path in (ROOT / "results").glob("claude-*.jsonl"):
        done |= {(r["model"], r["prompt_id"], r["run"]) for r in map(json.loads, open(path))}
    jobs = [(m, p, n) for n in range(1, args.runs + 1) for m in args.models for p in prompts
            if (m, p["id"], n) not in done]

    def work(job):
        model, prompt, run = job
        if STOP.is_set():
            return "skipped"
        row = ask(model, prompt["prompt"], args.stop_at)
        if row["errors"]:
            print(model, prompt["id"], row["errors"], flush=True)
            return "failed"
        with LOCK, open(ROOT / "results" / f"{model}.jsonl", "a") as file:
            file.write(json.dumps({"model": model, "prompt_id": prompt["id"], "run": run, **row}, ensure_ascii=False) + "\n")
        return "saved"

    with ThreadPoolExecutor(args.workers) as pool:
        outcomes = list(pool.map(work, jobs))
    print({o: outcomes.count(o) for o in set(outcomes)})


main()
