# Where the rules bundle (0.17) loses: raw-trace research, 2026-10-23

Source: kaggle_out/rich-rules (61 dev tasks, 16 pass), cross-checked on rich-noan and rich.
Gold patches from data/tasks.jsonl; scorer behaviour from research/05_official_harness.md.

## Failure split (45 failures)
| bucket | tasks |
|---|---|
| right file edited, fix wrong | 24 |
| no source edit, although the right file was opened | 15 |
| never opened the right file / edited only wrong files | 6 |

Localization is not the problem: in 15 of 17 no-edit failures the agent touched the gold file
within its first 1-3 calls (5-10 s), then spent 30-50 calls reading and rerunning /tmp scripts.

## Wrong fixes are too narrow
- Agent patch median 6 changed lines vs gold 15.5; 10 of 24 are under half the gold size.
- 16 of 24 changed a different function than the gold fix (same file); 6 missed a second gold file.
- Test failures are mostly AssertionError (12): behaviour wrong, not crashes.

## Hanging commands
The prompt says `python /tmp/repro.py` with no timeout; the harness command timeout is 300 s.
Bugs that hang or wait for input (rich infinite loops, Prompt reading stdin) freeze the task for
5 of its 6 minutes: rich_4006 (315 s), rich_3480 (314 s), rich_3882 (303 s). In rich_3480 and
rich_4006 the agent had already confirmed the bug ("Bingo! Infinite loop confirmed") when time ran out.
eval_config timeout_seconds must stay high: it is also the grading pytest timeout.

## Not a problem
Edits lost after the last submit_patch: 1 task. Tasks with no submit_patch still get graded
through the working-tree fallback (4 such tasks passed).

## Candidate built
dist/rules-tmo (sha ef60b9958531): rules with only the two repro/test commands wrapped in
`timeout 20 ... </dev/null` and `timeout 120 pytest`. No caps, no new rules.
Expected: recovers part of 3/61 dev tasks and frees ~15 min per 61 tasks; small but low risk.
The bigger bucket (narrow wrong fixes) needs dev A/B testing before any Kaggle slot.

## Addendum: experiment loops before the first edit (rules run; noan in brackets)
Experiment-script runs (python -c, /tmp/repro) before the first source edit:
- passes: 12/16 ran 1-3 (noan 12/14); four ran 5, 6, 10, 17.
- failures that never edited: 10/16 ran 6-19 (noan 9/16 ran 6-11).
Candidate dist/rules-3runs (sha 0321cad7e32a): one sentence in Reproduce, "Run at most 3 experiment
scripts before your first source edit; then edit your best hypothesis and use the script to check the fix."
Risk: the 4 slow passes. Needs a dev A/B (kaggle_cells/rules-3runs.txt) before or alongside a Kaggle slot.

## Other checks
- hints_text is empty for all 129 dev tasks, so the agent never gets hints.
- Hidden tests always extend an existing test file (45/45 failures); passes opened it 9/16, failures 21/45.
  Weak signal, not acted on.

## 2026-10-24: Kaggle re-runs are (near-)deterministic
Every unchanged resubmission repeated its score exactly: think1024 0.12/0.12, think512 0.13/0.13,
noan 0.13/0.13, rules 0.17/0.17. Our dev runs are not deterministic (rules 16 vs 15, 3 tasks differ),
but the scorer evidently replays the same trajectories for the same bundle. Consequences:
- A "confirm" resubmission tells us nothing new; it costs a slot and returns the same number.
- Each different bundle is one draw. Any prompt change re-rolls the trajectories, so the 0.17 can be a
  favourable draw for rules on this public half, not a higher true level.
- Four changes on top of rules all landed at 0.12-0.13 on Kaggle while two of them (tmo 17, 3runs 18)
  beat both rules dev runs (16, 15). Kaggle single draws cannot rank them; dev paired runs can.
- Final selection: pick by the best evidence of true level (dev mean + Kaggle), not by the public max,
  which over-fits the public 50%.
