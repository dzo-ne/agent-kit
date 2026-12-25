#!/usr/bin/env python3
"""Compare Opus doing small tasks itself with Opus handing them to a Sonnet subagent.

  CLAUDE=/path/to/claude ./run.py --work DIR --out results.jsonl --runs 1 [--task T] [--length L]

DIR must be outside any repo. Each run is a fork of a saved conversation (short or long), so
both workflows start from the same history. Runs go one at a time, workflows alternating.
"""
import argparse
import json
import os
import shutil
import subprocess
import sysconfig
import time
from collections import Counter
from pathlib import Path

from tasks import TASKS, build

OPUS, SONNET = "claude-opus-5-6", "claude-sonnet-5-6"
# $ per million tokens (first-party API list prices, 2026-12-10)
PRICES = {OPUS: dict(input=4, write_5m=5, write_1h=8, read=0.20, output=20),
          SONNET: dict(input=2, write_5m=2.5, write_1h=4, read=0.10, output=10)}
WORKFLOWS = {
    "inline": "Do this yourself, without subagents.",
    "offload": "Hand this to a subagent with `model: sonnet` and a complete brief instead of doing it "
               "inline, then verify its report before telling me it's done.",
}
LONG_FILES = ["argparse.py", "subprocess.py", "tarfile.py", "typing.py", "inspect.py"]
CLAUDE = os.environ.get("CLAUDE", "claude")


def claude(prompt, cwd, *extra):
    cmd = [CLAUDE, "-p", "--model", OPUS, "--effort", "medium", "--strict-mcp-config",
           "--output-format", "stream-json", "--verbose",
           "--allowedTools", "Bash,Read,Edit,Write,Glob,Grep,Agent", "--max-budget-usd", "5", *extra]
    start = time.time()
    p = subprocess.run(cmd, input=prompt, cwd=cwd, capture_output=True, text=True, timeout=900)
    events = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if not result or result.get("is_error"):
        raise SystemExit(f"claude failed: {p.stderr[-800:]} {str(result)[:800]}")
    return events, result, time.time() - start


def base(length, work, repo):
    """Session to fork for this conversation length; made once and kept in work/base.json."""
    saved = work / "base.json"
    ids = json.loads(saved.read_text()) if saved.exists() else {}
    if length not in ids:
        prompt = "We'll work on a small Python repo here. Reply with OK."
        if length == "long":
            lib = Path(sysconfig.get_path("stdlib"))
            prompt = "Background reading:\n\n" + "\n\n".join(
                (lib / f).read_text() for f in LONG_FILES) + "\n\n" + prompt
        _, result, _ = claude(prompt, repo)
        ids[length] = dict(session=result["session_id"], cost=result["total_cost_usd"],
                           usage=result["modelUsage"])
        saved.write_text(json.dumps(ids))
    return ids[length]


def subtract_base(usage, base_usage):
    """A resumed session's totals include the conversation it was forked from; take that out."""
    return {m: {k: v - base_usage.get(m, {}).get(k, 0) for k, v in u.items()
                if k.endswith("Tokens") and k not in ("contextWindow", "maxOutputTokens") or k == "costUSD"}
            for m, u in usage.items()}


def tokens(events):
    """Input tokens per model, counting each API response once, plus the first call of each agent.

    Output counts in stream events are partial, so use model_usage for output and cost."""
    last = {}
    for e in events:
        m = e.get("message") or {}
        if e.get("type") == "assistant" and m.get("usage"):
            last[m["id"]] = (m["model"], bool(e.get("parent_tool_use_id")), m["usage"])
    total = {}
    for model, sub, u in last.values():
        c = u.get("cache_creation") or {}
        t = total.setdefault(("sub:" if sub else "main:") + model, Counter())
        prefix = u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
        t.setdefault("first_read", u.get("cache_read_input_tokens", 0))
        t.setdefault("first_prefix", prefix)
        t.update(calls=1, input=u.get("input_tokens", 0), read=u.get("cache_read_input_tokens", 0),
                 write_5m=c.get("ephemeral_5m_input_tokens", 0),
                 write_1h=c.get("ephemeral_1h_input_tokens", 0))
    return {k: dict(v) for k, v in total.items()}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--runs", type=int, default=1)
    a.add_argument("--task", choices=TASKS, action="append")
    a.add_argument("--length", choices=["short", "long"], action="append")
    a = a.parse_args()
    raw = a.work / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for length in a.length or ["short", "long"]:
        repo = a.work.resolve() / length / "app"
        for i in range(a.runs):
            for task in a.task or TASKS:
                order = list(WORKFLOWS) if i % 2 == 0 else list(WORKFLOWS)[::-1]
                for flow in order:
                    shutil.rmtree(repo, ignore_errors=True)
                    repo.mkdir(parents=True)
                    start = base(length, a.work, repo)
                    build(task, repo)
                    prompt = f"{TASKS[task][2]}\n\n{WORKFLOWS[flow]}"
                    events, result, secs = claude(prompt, repo, "--resume", start["session"],
                                                  "--fork-session")
                    agents = [b["input"].get("model") for e in events if e.get("type") == "assistant"
                              for b in e["message"]["content"]
                              if b.get("type") == "tool_use" and b["name"] in ("Agent", "Task")]
                    row = dict(length=length, task=task, workflow=flow, run=i,
                               passed=TASKS[task][1](repo, result.get("result") or ""),
                               followed=agents == ([] if flow == "inline" else ["sonnet"]),
                               agents=agents, seconds=round(secs), cost=result["total_cost_usd"] - start["cost"],
                               model_usage=subtract_base(result["modelUsage"], start["usage"]), stream_tokens=tokens(events))
                    with a.out.open("a") as f:
                        f.write(json.dumps(row) + "\n")
                    name = f"{length}-{task}-{flow}-{int(time.time())}.jsonl"
                    (raw / name).write_text("\n".join(map(json.dumps, events)))
                    print(length, task, flow, f"${row['cost']:.3f}", f"{secs:.0f}s",
                          "pass" if row["passed"] else "FAIL", agents, flush=True)


if __name__ == "__main__":
    main()
