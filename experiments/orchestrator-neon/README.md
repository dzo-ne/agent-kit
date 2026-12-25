# Does Orchestrator (Neon) save tokens over Neon (Medium)?

**Not in these tests.** Running `Orchestrator (Neon)` on 3 small-to-medium coding tasks used **2.03× more non-cached tokens** (`uncached_in + output`), **2.75× more output tokens**, and **~2.5–3× more wall-clock time** than `Gemini Neon (Medium)`, even after excluding steps canceled by a mid-run server restart. Every run of both models passed all of its unit tests.

## Results

2026-12-25, Antigravity subagents (`Workspace: "branch"`), 1 run per task per model, `DONE` steps only (the 2 restart-canceled steps on Orchestrator Tasks 1 and 2 are excluded from the table and preserved in `results.jsonl`).

| Task | Model | Tests | LLM calls | Uncached in | Cache read | Output | Non-cached (`in+out`) | All tokens | Seconds |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `mdcheck` | `Neon (Medium)` | 15/15 | 6 | 49,096 | 80,426 | 10,823 | 59,919 | 140,345 | 91 |
| `mdcheck` | `Orchestrator (Neon)` | 18/18 | 7 | 81,290 | 158,953 | 27,845 | 109,135 | 268,088 | 199* |
| `dagrun` | `Neon (Medium)` | 16/16 | 5 | 47,283 | 65,493 | 9,792 | 57,075 | 122,568 | 66 |
| `dagrun` | `Orchestrator (Neon)` | 23/23 | 8 | 85,904 | 202,428 | 27,828 | 113,732 | 316,160 | 194* |
| `ttl-lru` | `Neon (Medium)` | 10/10 | 6 | 28,978 | 99,741 | 6,864 | 35,842 | 135,583 | 58 |
| `ttl-lru` | `Orchestrator (Neon)` | 15/15 | 10 | 67,332 | 279,056 | 19,952 | 87,284 | 366,340 | 178† |
| **Total** | **`Neon (Medium)`** | **41/41** | **17** | **125,357** | **245,660** | **27,479** | **152,836** | **398,496** | **215** |
| **Total** | **`Orchestrator (Neon)`** | **56/56** | **25** | **234,526** | **640,437** | **75,625** | **310,151** | **950,588** | **571** |

- **`mdcheck`**: single-file Markdown frontmatter + duplicate heading + relative link validator + `unittest` suite.
- **`dagrun`**: multi-file DAG task scheduler package (`models.py`, `scheduler.py`, `cli.py`) + `unittest` suite.
- **`ttl-lru`**: test-driven debugging and fix of a buggy TTL+LRU cache with 7 seeded/spec requirements.
- **\*Tasks 1 & 2 (`Orchestrator`)**: a server restart at `03:40:08Z` canceled step 3 mid-generation; seconds shown are post-restart completion time (raw total wall-clock including the canceled step was 304s and 299s).
- **†Task 3 (`Orchestrator`)**: zero canceled steps (the restart occurred during a ~10s gap between step 7 and step 9, and step 9 still hit cache with `30,165` `cache_read_tokens`). It still showed the largest token gap (**2.44×** non-cached, **2.91×** output).

## Why

- **Much larger thinking/output bursts in `Orchestrator (Neon)`:** On `mdcheck` and `dagrun`, Orchestrator's main implementation step emitted **22,965** and **25,483** output tokens, compared to **8,895** (across 2 steps) and **8,020** on `Neon (Medium)`. Programmatic subagent invocation exposes `Orchestrator (Neon)` as a single preset without a thinking-level knob, so it appears to run with a higher planner thinking budget than `Neon (Medium)`.
- **Cache-miss spikes and extra turns:** Orchestrator took more LLM turns (25 vs. 17), did extra review/polish edits after tests already passed, and hit large uncached-input resets (`38,487` on `mdcheck`, `41,267` on `dagrun`, `19,840` on `ttl-lru` with `cache_read_tokens = 0`), consistent with planner↔executor handoff overhead.
- **Broader test suites:** Orchestrator wrote more tests (56 vs. 41 total) and covered a few extra edge cases, though both satisfied every requirement in the prompt.

## Limits

- **No Neon vs. Helium split in transcripts:** Every Orchestrator step logs `"model": "gemini-pro-orchestrator-neon"` in `transcript.jsonl`, so raw token counts don't show what fraction ran on cheaper Helium vs. Neon or how subscription quota weights them.
- **No UI "Medium" knob on subagents:** This tested `Orchestrator (Neon)` as exposed by `invoke_subagent` against `Gemini Neon (Medium)`. Comparing UI-selected Orchestrator at Medium requires running the same prompt in fresh UI chats and comparing their `transcript.jsonl` files.
- **Single run per task, small self-contained tasks:** One run each on greenfield/small-file tasks. Longer, multi-step execution-heavy sessions on larger repos were not tested.

## Data

Raw per-run and per-step token counts from each subagent's `transcript.jsonl` are recorded in [`results.jsonl`](results.jsonl).
