# Submission bundles

Every folder here is a complete Kaggle submission. Each one holds `agent.yaml`, `configs/sampling.yaml`,
`eval_config.yaml` and `prompts/system.md`; some early ones also add a sub-agent and skills.

To rebuild a zip:

```bash
python3 scripts/validate_submission.py bundles/public024_vis      # must print OK
python3 scripts/package_submission.py --src bundles/public024_vis --out dist/public024_vis/submission.zip
```

Scores are the fraction of hidden tasks solved. The public set has about 58 tasks, so 0.017 is roughly one task.

- **error** means the run did not finish inside Kaggle's 12-hour limit, or it crashed.
- Each bundle changes **one thing** from its parent.
- Two numbers in a cell (`a / b`) mean the same zip was submitted twice.
- The reasoning behind every row is in [`docs/experiments.md`](../docs/experiments.md).

## Phase 1: the public baseline (a coder agent plus a read-only analyzer sub-agent)

| Bundle | Change vs parent | Public | Private |
|---|---|---|---|
| `top15` | Public 0.12-0.15 bundle, byte-for-byte (control) | 0.10 | 0.06 |
| `top15_plus` | + five prompt "fixes" | 0.05 | n/a |
| `top15_esc` | + one sentence on JSON-escaped tool output | 0.06 | 0.06 |
| `top15_cs_clean` | + code-search skill on the analyzer | error (12 h) | – |
| `top15_cs_t6` | + skill and a 6-minute task cap | 0.00 | 0.00 |
| `top15_t6` | top15 + 6-minute task cap only (fits 12 h) | 0.08 / 0.10 | 0.03 / 0.01 |
| `top15_t6_think` | + coder thinking on (budget 1024) | 0.12 / 0.12 | 0.12 / 0.13 |
| `top15_t6_think2k` | thinking budget 2048 | 0.10 | 0.13 |
| `top15_t6_think512` | thinking budget 512 | 0.13 / 0.13 | 0.10 / 0.08 |
| `top15_t6_think512_noan` | − analyzer sub-agent (single agent) | 0.13 / 0.13 | 0.12 / 0.10 |
| `top15_t6_think512_noan_rules` | + four behaviour rules (scratch files in /tmp, parallel implementations, exact names, git status) | 0.17 / 0.17 | 0.15 / 0.08 |
| `rules_edit12` | + "edit a source file by call 12" | 0.13 | 0.15 |
| `top15_t6_think512_noan_rules_budget` | + public 0.24 budget (8 min / 28 calls) | 0.12 | 0.12 |
| `top15_t6_think512_noan_rules_12b` | model swapped to Gemma 4 12B | error (12 h) | – |
| `top15_t6_think512_noan_rules_editloop` | + fallback line for failed edits | 0.13 | 0.15 |
| `top15_t6_think512_noan_rules_tmo` | + timeouts on repro/test commands | 0.13 | 0.13 |
| `top15_t6_think512_noan_rules_tmo_3runs` | + at most 3 experiment scripts before editing | 0.12 | 0.12 |
| `top15_t6_think512_noan_rules_3runs` | rules + 3-script cap only | 0.10 | 0.10 |

## Phase 2: the flexonafft budget-aware bundle (single agent, thinking 4096, 28 tool calls)

| Bundle | Change vs parent | Public | Private |
|---|---|---|---|
| `flexonafft_022` | Public 0.22 bundle unchanged (8 min) | error | – |
| `flexonafft_7min` | 8 → 7 minutes per task (fits 12 h) | 0.17 | 0.15 |
| `flexonafft_7min_tmo` | + command timeouts | 0.15 | **0.17** |
| `flexonafft_7min_calls36` | 28 → 36 tool calls | 0.17 | **0.17** |
| `flexonafft_7min_think2k` | thinking 4096 → 2048 | 0.15 | **0.17** |
| `flexonafft_7min_temp03` | temperature 0.2 → 0.3 | 0.15 | 0.12 |
| `flexonafft_7min_par` | + parallel-implementations rule | 0.13 | **0.17** |
| `flexonafft_7min_tmp` | + scratch-files-in-/tmp rule | 0.13 | 0.15 |
| `flexonafft_7min_status` | + git-status cleanup rule | 0.13 | 0.08 |

## Phase 3: the public 0.24 bundle (flexonafft at 8 min + four rules)

| Bundle | Change vs parent | Public | Private |
|---|---|---|---|
| `public024` | Public 0.24 bundle unchanged | 0.15 | 0.13 |
| `public024_tail` | test output piped through `tail -n 40` (the harness keeps only the first 5,000 chars) | **0.20** | 0.13 |
| `public024_vis` | tail + every command kept under the 5,000-char cut | **0.20** | 0.15 |
| `public024_vis9` | vis + 9-minute cap | error (12 h) | – |
| `public024_p2p` | vis + run the whole test file | 0.13 | 0.12 |
| `public024_editcheck` | vis + compile check after loose edits | 0.17 | 0.13 |
| `public024_cap4k` | max_output_tokens 4096, thinking 2048 | 0.15 | **0.17** |
| `public024_notes` | + "memory" lines that survive context compaction | 0.15 | 0.13 |
| `public024_tail_calls36` | tail + 36 tool calls | error (12 h) | – |
| `public024_testread` | + read the existing tests before editing | 0.13 | **0.17** |
| `public024_earlyedit` | + tighter call plan (edit by call 6) | 0.18 | 0.08 |
| `public024_vis_r2` … `_r4`, `public024_tail_r2`, `_r3` | fresh draws of vis / tail (one comment byte changed) | 0.15-0.18 | 0.08-0.13 |
| `public024_tbshort` | vis + `pytest --tb=short --disable-warnings` | 0.15 | 0.10 |
| `public024_clock` | vis + `get_status` time checks | 0.13 | 0.15 |

The earliest experiments, single-agent "anchor" variants from 24-30 September, are in [`../variants/`](../variants/).
