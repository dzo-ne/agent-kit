# Does handing small tasks to Sonnet save anything?

**Not in these tests.** Opus handing a task to a Sonnet subagent and checking the result cost
more, used more tokens and took longer than Opus doing the task itself, in all 8 comparisons.
Every run of both workflows got the task right.

## Results

2026-12-25, Claude Code 2.1.358, Opus 5.6 at medium effort, Sonnet 5.6 as the subagent. Three runs
each. Cost is at API list prices.

| History | Task | Workflow | Runs | Passed | Cost (range) | Cold subagent | Opus cost | Tokens | Opus output | Opus calls | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| short | `doc-edit` | inline | 3 | 3 | $0.044 (0.043-0.045) | $0.044 | $0.044 | 123k | 450 | 3.0 | 7 |
| short | `doc-edit` | offload | 3 | 3 | $0.140 (0.134-0.143) | $0.199 | $0.079 | 286k | 1,194 | 3.7 | 25 |
| short | `many-steps` | inline | 3 | 3 | $0.087 (0.083-0.089) | $0.087 | $0.087 | 168k | 1,299 | 4.0 | 13 |
| short | `many-steps` | offload | 3 | 3 | $0.320 (0.313-0.326) | $0.379 | $0.116 | 1,199k | 1,934 | 4.0 | 62 |
| short | `run-tests` | inline | 3 | 3 | $0.053 (0.053-0.054) | $0.053 | $0.053 | 125k | 530 | 3.0 | 7 |
| short | `run-tests` | offload | 3 | 3 | $0.150 (0.145-0.154) | $0.209 | $0.083 | 254k | 1,216 | 3.0 | 25 |
| short | `wide-search` | inline | 3 | 3 | $0.239 (0.231-0.248) | $0.239 | $0.239 | 147k | 1,060 | 3.0 | 12 |
| short | `wide-search` | offload | 3 | 3 | $0.320 (0.312-0.325) | $0.379 | $0.139 | 387k | 1,971 | 3.7 | 52 |
| long | `doc-edit` | inline | 3 | 3 | $0.171 (0.169-0.173) | $0.171 | $0.171 | 752k | 509 | 3.0 | 8 |
| long | `doc-edit` | offload | 3 | 3 | $0.309 (0.303-0.321) | $0.368 | $0.255 | 1,127k | 1,389 | 4.0 | 25 |
| long | `many-steps` | inline | 3 | 3 | $0.252 (0.252-0.253) | $0.252 | $0.252 | 1,007k | 1,268 | 4.0 | 13 |
| long | `many-steps` | offload | 3 | 3 | $0.476 (0.462-0.490) | $0.535 | $0.281 | 2,022k | 1,935 | 4.0 | 65 |
| long | `run-tests` | inline | 3 | 3 | $0.181 (0.181-0.182) | $0.181 | $0.181 | 754k | 641 | 3.0 | 8 |
| long | `run-tests` | offload | 3 | 3 | $0.271 (0.262-0.282) | $0.330 | $0.208 | 881k | 1,325 | 3.0 | 25 |
| long | `wide-search` | inline | 3 | 3 | $0.370 (0.364-0.375) | $0.370 | $0.370 | 778k | 1,030 | 3.0 | 13 |
| long | `wide-search` | offload | 3 | 3 | $0.435 (0.426-0.445) | $0.494 | $0.258 | 987k | 1,790 | 3.0 | 51 |

- **History**: how much conversation came before the task. Opus's first call was about 40k tokens
  (short) or 250k (long).
- **Passed**: the outcome was right and the workflow was followed.
- **Cold subagent**: the cost if none of Sonnet's opening prompt had been cached. The runs were close
  together, so part of it was. Occasional handoffs are likelier to be cold.
- **Tokens**: all models, cache reads included.

## Why

- A handoff doesn't free Opus: writing the brief, reading the report and checking the work took it
  3 to 4 calls, the same as doing the task.
- Sonnet costs half as much per token, but starts with an opening prompt of about 34k tokens. On
  `many-steps` it also took about 25 calls, where Opus scripted the fixes in 4.
- Handing off lowered Opus's own cost only on `wide-search`, which reads 40 files: by 42% (short) and
  30% (long). Sonnet's cost outweighed that.

## When it might pay

Not tested, because Opus never needed more than about 4 calls. Dividing the cost of a handoff by
Opus's average cost per call suggests break-even at roughly 4 to 8 Opus calls in a long conversation,
and 4 to 15 in a short one. The low end is for tasks that read a lot.

## Limits

- Small made-up repos and a prompt that names the workflow outright.
- No MCP servers. A desktop session has more tools, so both agents would start with a larger prompt.
- Cost at list prices isn't the same as how a subscription counts usage, which wasn't measured.

## Running it again

```bash
CLAUDE=/path/to/claude ./run.py --work /tmp/offload --out results.jsonl --runs 3
./summarize.py results.jsonl
```

All 48 runs and the conversations they start from cost about $14 at list prices. `--task` and
`--length` run a part of it. Tasks and their graders are in `tasks.py`.

Traps:

- A forked session's totals include the conversation it was forked from. `run.py` subtracts it.
- Output counts in the event stream are partial, so cost and output come from the final result.
