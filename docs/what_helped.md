# What helped, what didn't, and the road to 0.30+

Last updated 2026-10-18. The public LB uses about 58 tasks, so **one task ≈ 0.017**.
- 0.17 ≈ 10 tasks solved.
- 0.30 ≈ 17-18 tasks solved. We need about **+8 tasks**.

Noise between identical runs is about ±0.03 (±2 tasks), so judge every change by the mean of 2+ runs and by the per-task dev A/B.

## Score history (public LB)

| Bundle | What changed | Scores | Verdict |
|---|---|---|---|
| top15-t6 | no thinking | 0.08, 0.10 | baseline |
| top15-t6-think | coder thinking 1024 | 0.12, 0.12 | **helped** (+0.03) |
| think2k | thinking 2048 | 0.10 | hurt: slower, less time to act |
| think512 | thinking 512 | 0.13, 0.13 | **helped** a little (small = faster) |
| think512-noan | removed the code_analyzer sub-agent | 0.13, 0.13 | neutral on LB; +1/61 on dev; fixed timeouts |
| **think512-noan-rules** | 4 prompt rules (below) | **0.17** (confirm pending) | **helped** (+0.04) |

## What actually moved the needle, and why

1. **Thinking budget, small but on (0 → 1024 → 512).** No thinking was too weak; big budgets (2048) burned the 6-minute clock. 512 is the sweet spot.
2. **Removing the analyzer sub-agent.** It used a median of 260 of 360 s per task.
   - No-edit timeouts went from 20 to 3 of 61.
   - The freed time did not turn into passes by itself, but it is what made rule 3 below pay off.
3. **Prompt rules (the 0.13 → 0.17 jump):**
   - *Scratch files only in /tmp.* This is the main win. The agent used to fix the right file but leave `repro.py` in the repo. That file goes into the patch and the task is graded as a fail. On dev, 24 stray files went to 0.
     - Example: rich_3470 changed from fail to pass with the same fix and no stray file.
   - *`git status --short`, then delete scratch files before submitting.* This backs up the rule above.
   - *Change every parallel implementation (sync/async, Client/AsyncClient, `__all__`).* Helped on rich_3777 and rich_4077.
   - *Exact names and messages from the issue; never conclude "no change needed".*
   - Dev A/B: 16 vs 14 of 61 (+5 fixed, −3 broke).

## What did NOT help

- Bigger thinking budgets (2048).
- The analyzer sub-agent: it ate the clock.
- Graph tools (`search_similar_code` etc.): they need exact fully-qualified ids and usually return nothing. They are only kept out of the main agent's way.

## Where the remaining failures are (dev, rules bundle, 61 tasks: 16 pass)

| Bucket | Count | Meaning |
|---|---|---|
| WRONG_FIX | 18 | edited the right file, but the tests still fail |
| WRONG_FILE | 16 | never edited the right source file |
| EDIT_LOOP | 6 | repeated failed `edit_file` attempts |
| TIMEOUT_NOEDIT | 3 | ran out of time without any edit |
| other | 2 | |

16 failures never edit source at all: the agent writes its repro (now in /tmp) and stops there.

## Road to 0.30+: next changes, one at a time, biggest bucket first

Each change gets a dev A/B on the same 61 tasks first. Submit only on a clear dev gain (+3 tasks or more).

1. **Call plan with "edit by call 12"** (from the public 0.24 notebook). Target: the 16 no-source-edit failures.
   The 0.24 author measured that runs with no edit by call 12 fail 87% of the time.
   Expected gain: +2 to +4 tasks.
2. **Budget like the 0.24 notebook:** 8-minute cap instead of 6, a 28 tool-call cap, and `timeout_seconds` 240.
   That notebook says the scoring pytest uses the same timeout, so a correct patch can be scored as a fail if it is too short.
   Must stay inside the 12-hour total for the roughly 120 hidden tasks.
   Expected gain: +1 to +3.
3. **Fix the EDIT_LOOP bucket (6 tasks):** after 2 failed edits, re-read the exact lines, or replace via a heredoc Python one-liner that asserts exactly one match (0.24 notebook rule).
   Expected gain: +1 to +2.
4. **Verify against the issue's own example (for the WRONG_FIX bucket).**
   - Run the snippet from the issue as a one-off `python -c`.
   - Run the closest existing test file with `-k` before submitting.
   - Fix once on failure.

   Expected gain: +1 to +3.
5. **Prompt parity with the 0.24 notebook:** port its remaining rules (FastAPI `docs_src/` edits, sibling-pattern copying for features), then diff against ours line by line.

If 1 to 4 each land near the low end, we reach about 0.24 to 0.27. Reaching 0.30+ likely also needs 5, or a LoRA fine-tune on the dev traces (scaffolding exists: `scripts/build_sft.py`, `scripts/train_lora.py`).

## Final-selection rule

Pick two well-confirmed, different designs: the best mean (currently rules) plus the best different fallback (noan, 0.13 × 2).

## Note 2026-10-18: public 0.18 / 0.22 notebooks (see research/12_public_018_022.md)
- flexonafft's 0.22 bundle (and the 0.24 leader, same family) already contains our road steps 1-4:
  edit by call 12, 8 min / 28 calls / 80 turns / 240 s, heredoc edit fallback, verify on nearest test.
  It lacks our /tmp scratch rule and parallel-implementation rule.
- Noise is about +-0.04 per public run (same bundles: 0.06-0.12; 0.12-0.20), larger than one small change.
- Time is the binding limit: the 8-minute cap projects to 11.6-13 h for ~120 tasks.
- Option (not adopted yet; current plan stays bit by bit): after edit12, submit their full
  procedure + budget plus our two rules as one bundle. 0.30+ likely needs LoRA or better localization.
