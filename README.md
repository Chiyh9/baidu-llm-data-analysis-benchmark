# Baidu LLM Data-Analysis Pilot Benchmark

Pilot benchmark (n=10) comparing ERNIE and GPT-4o on data-analysis tasks.
Follow-up to a Baidu Data Analysis internship (Apr–Jun 2026).

## What this is

- 10 fixed tasks, same prompt for both models, temperature default.
- Rule-based scoring for objective tasks (JSON / SQL / numbers), manual rubric for long-form tasks.
- No API keys needed. Stdlib only.

## Tasks

| ID | Title | Type |
|---|---|---|
| task1 | Multi-condition format control | structured_output |
| task2 | Role setting and depth (Tesla) | long_form |
| task3 | SQL single-table DAU | sql |
| task4 | SQL multi-table JOIN top-3 cities | sql |
| task5 | Data cleaning: ages | short_answer |
| task6 | Chart recommendation | short_answer |
| task7 | Insight summary without fabrication | short_answer |
| task8 | Anomaly diagnosis: DAU -20% | short_answer |
| task9 | Product comparison: PostHog vs Amplitude | short_answer |
| task10 | Agent Skill design | short_answer |

See `tests.json` for the exact prompts and checks.

## How to reproduce

1. Pick a task from `tests.json`, copy its `prompt` verbatim.
2. Send it to ERNIE (Wenxin Yiyan) and to GPT-4o, temperature default.
3. Save each output as a text file, e.g. `results/task1_ernie.txt`.
4. Score it:

```bash
python score.py --task task1 --model ERNIE --output results/task1_ernie.txt
python score.py --task task4 --model GPT-4o --output results/task4_gpt.txt
python score.py --summary
```

For tasks 2, 5, 6, 8, 9, 10 the script prints the manual rubric instead of inventing a score. Score those by hand and save a JSON file in `results/` with `task`, `model`, `score`, `checks`.

## Results (2026-11-30, pilot, n=10, all tasks run)

| Task | ERNIE | GPT-4o | Result |
|---|---|---|---|
| 1 Structured JSON | 4/4 | 4/4 | Tie |
| 2 Tesla analysis | 2/4, figures without sources | 4/4, no unverified numbers | GPT leads |
| 3 Single-table SQL | 4/4 | 4/4 | Tie |
| 4 Multi-table SQL | 4/4 | 4/4 | Tie |
| 5 Data cleaning | 3/3 | 3/3, more complete | Tie, GPT slightly more complete |
| 6 Chart recommendation | 4/4 | 4/4, more nuanced | Tie, GPT slightly more nuanced |
| 7 Insight, no fabrication | 3/3, over-inference | 3/3, explicit causality caution | Tie, GPT leads on rigor |
| 8 Anomaly diagnosis | 3/3 | 3/3 | Tie |
| 9 PostHog vs Amplitude | 4/4 | 3/4, strong LLM-observability point | ERNIE leads on rubric |
| 10 Agent Skill design | 4/4 | 2/4 on rubric | ERNIE leads on rubric |

Metrics: NL2SQL accuracy (tasks 3, 4) 100% / 100%; chart recommendation (task 6) 100% / 100%; insight factual accuracy (task 7) 100% / 100%; multi-step reasoning (tasks 4, 8, 10) 100% ERNIE, 67% GPT.

Preliminary conclusions (n=10, not a large-scale benchmark):
1. No gap on structured format and single-step SQL.
2. GPT wins on structural completeness and factual caution; ERNIE wins on product and Agent-domain knowledge (tasks 9, 10).
3. The gap is in validation and causal judgement, not generation.

## Limitations

- Pilot only (n=10). Do not present as a large-scale benchmark.
- ERNIE figures in task2 were not source-verified; do not cite them as facts.
- Long-form tasks are manually scored; inter-rater agreement not measured.

## Files

- `tests.json` — all 10 tasks, prompts, expected answers, checks
- `score.py` — rule-based scorer (stdlib only)
- `results/` — scored outputs (JSON)
- `../baidu-benchmark-10-tasks.md` — full task list with scoring notes (in the parent folder)
