#!/usr/bin/env python3
"""Print the results table from results.jsonl files: ./summarize.py results.jsonl"""
import json
import sys
from collections import defaultdict
from statistics import mean

from run import OPUS, PRICES, SONNET

rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
groups = defaultdict(list)
for r in rows:
    groups[r["length"], r["task"], r["workflow"]].append(r)


def tokens(r, model=None):
    keys = ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "outputTokens")
    return sum(u[k] for m, u in r["model_usage"].items() if model in (None, m) for k in keys)


def cost_with_subagent_cache(r, warm):
    """Cost if the subagent's opening prompt had been all in the cache (warm) or not at all."""
    p, cost = PRICES[SONNET], r["cost"]
    s = r["stream_tokens"].get("sub:" + SONNET)
    if s:
        moved = s["first_prefix"] - s["first_read"] if warm else -s["first_read"]
        cost -= moved * (p["write_5m"] - p["read"]) / 1e6
    return cost


print("| History | Task | Workflow | Runs | Passed | Cost (range) | Cold subagent | Opus cost "
      "| Tokens | Opus output | Opus calls | Seconds |")
print("|" + " --- |" * 12)
for (length, task, flow), rs in sorted(groups.items(), key=lambda g: (g[0][0] != "short", g[0][1:])):
    costs = [r["cost"] for r in rs]
    print(f"| {length} | `{task}` | {flow} | {len(rs)} | {sum(r['passed'] and r['followed'] for r in rs)} "
          f"| ${mean(costs):.3f} ({min(costs):.3f}-{max(costs):.3f}) "
          f"| ${mean(cost_with_subagent_cache(r, False) for r in rs):.3f} "
          f"| ${mean(r['model_usage'][OPUS]['costUSD'] for r in rs):.3f} "
          f"| {mean(tokens(r) for r in rs) / 1000:,.0f}k "
          f"| {mean(r['model_usage'][OPUS]['outputTokens'] for r in rs):,.0f} "
          f"| {mean(r['stream_tokens']['main:' + OPUS]['calls'] for r in rs):.1f} "
          f"| {mean(r['seconds'] for r in rs):.0f} |")
