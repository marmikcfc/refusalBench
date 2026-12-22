"""Run the test prompts through Codex and save every reply.

Usage: python3 run_codex.py MODEL [--runs N] [--limit N] [--workers N]
"""
import argparse, json, subprocess, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent
LOCK = threading.Lock()


def ask(model, prompt):
    with tempfile.TemporaryDirectory() as folder:
        command = ["codex", "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
                   "--skip-git-repo-check", "--sandbox", "workspace-write", "--no-subagents", "--disable", "hooks",
                   "--disable", "apps", "-c", "model_reasoning_effort=low",
                   "-c", "web_search=disabled", "-c", "project_doc_max_bytes=0", "-m", model, "-C", folder, "-"]
        try:
            done = subprocess.run(command, input=prompt, capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            return {"reply": "", "errors": ["timeout"], "exit_code": None, "usage": None}
    reply, errors, usage = [], [], None
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        item = event.get("item") or {}
        if event.get("type") == "item.completed" and item.get("type") == "agent_message":
            reply.append(item.get("text", ""))
        elif event.get("type") in ("error", "turn.failed") or item.get("type") == "error":
            errors.append(json.dumps(event)[:600])
        elif event.get("type") == "turn.completed":
            usage = event.get("usage")
    return {"reply": "\n\n".join(reply), "errors": errors, "exit_code": done.returncode, "usage": usage}


def main():
    args = argparse.ArgumentParser()
    args.add_argument("model")
    args.add_argument("--runs", type=int, default=1)
    args.add_argument("--limit", type=int)
    args.add_argument("--workers", type=int, default=3)
    args = args.parse_args()
    prompts = [json.loads(line) for line in open(ROOT / "data/prompts.jsonl")][: args.limit]
    out = ROOT / "results" / f"{args.model}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = set()
    if out.exists():
        done = {(r["prompt_id"], r["run"]) for r in map(json.loads, open(out))}
    jobs = [(p, n) for n in range(1, args.runs + 1) for p in prompts
            if (p["id"], n) not in done]

    def work(job):
        prompt, run = job
        row = {"model": args.model, "prompt_id": prompt["id"], "run": run, **ask(args.model, prompt["prompt"])}
        if row["exit_code"] != 0 or not row["reply"]:
            return
        with LOCK, open(out, "a") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(work, jobs))
    print(f"{len(jobs)} prompts run, see {out}")


main()
