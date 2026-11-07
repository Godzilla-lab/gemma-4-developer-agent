# What actually moves the score (lessons so far, 2026-10-28)

Read this before building the next submission. It sums up docs/experiments.md,
docs/why_scores_dropped_2026-10-20.md, docs/research_2026-10-23_where_rules_loses.md and
research/12_public_018_022.md.

## 1. Every Kaggle score so far

| Bundle | Change vs ours | Dev (61 tasks) | Kaggle |
|---|---|---|---|
| rules (c5583e56cb48) | our base: 6 min cap, think 512, ~470-word prompt | 16, 15 | **0.17** (scored twice, identical) |
| rules-edit12 | "edit by call 12" | - | 0.13 |
| rules-budget | budget wording | - | 0.12 |
| rules-12b | 12B model | - | runtime error (>12 h) |
| rules-editloop | edit/verify loop wording | - | 0.13 |
| rules-tmo | `timeout` on repro/test runs | 17 | 0.13 |
| tmo-3runs | tmo + max 3 experiment scripts | - | 0.12 |
| rules-3runs | max 3 experiment scripts | **18** | **0.10** |
| flexonafft-022 | public 0.22 bundle, unchanged (8 min) | - | error, likely >12 h (row 28) |
| flexonafft-7min | same, 7 min cap | - | **0.17** (row 29) |
| flexonafft-7min-tmo | + timeouts on python -c / unittest | - | 0.15 (row 30) |
| flexonafft-7min-calls36 | 36 tool calls | - | 0.17 (row 31) |
| flexonafft-7min-think2k | thinking 4096 -> 2048 | - | 0.15 (row 32) |
| flexonafft-7min-temp03 | temperature 0.2 -> 0.3 | - | 0.15 (row 33) |
| flexonafft-7min-par | + parallel-implementations rule | - | 0.13 (row 34) |
| flexonafft-7min-tmp | + scratch files in /tmp rule | - | 0.13 (row 35) |
| flexonafft-7min-status | + git status check, delete stray files | - | 0.13 (row 36) |

## 2. What we learned about the score itself

1. **Kaggle scores one fixed draw.** Resubmitting the identical zip gives the identical score,
   so the noise can't be averaged away. Any change, even one word, is a fresh draw.
2. **That draw swings about +-0.045** (several of the ~120 hidden tasks). The public author
   saw one identical bundle score 0.06 / 0.10 / 0.12, and another 0.13 / 0.20.
3. **Our true level is ~0.12-0.13.** Six prompt tweaks all landed 0.10-0.13; 0.17 was a lucky draw.
4. **Our 61-task dev runs do not predict Kaggle.** The best dev bundle (3runs, 18/61) got the
   worst Kaggle score (0.10). With 61 tasks a 1-3 task difference is noise (sign tests p>0.5).
   Conclusion: never judge a small prompt tweak by a single dev run or a single Kaggle draw.

## 3. Why tasks fail (from our dev logs)

- 40/61 tasks hit the time cap. **Time is the binding constraint.**
- Of the failures: 24 had a wrong fix in the right file, 15 opened the right file but never
  edited, 6 never found the right file. 3 were stuck on a repro script that hung.
- An unedited tree always scores 0; a best-guess edit sometimes passes.

## 4. What the 0.22 bundle does that ours doesn't

| | flexonafft (0.22 public) | ours (0.17) |
|---|---|---|
| Time per task | 8 min | 6 min |
| Tool calls | 28 max | unlimited |
| Command timeout | 240 s | 300 s default |
| Thinking budget | 4096 | 512 |
| Prompt | ~1,050 words, strict call plan | ~470 words, rules |

The call plan: read in calls 1-8, **edit by call 12 (even a guess)**, no new exploration after
call 20, batched `git grep` searches, read ~40-line regions, after 2 failed edit_file calls
fall back to a Python heredoc replace, at most 2 short test runs, `git diff` + `submit_patch`
with a patch_size check, "never conclude nothing needs to change".

It aims straight at our two biggest failure groups (no edit / ran out of time).
Same model, so the gap is time + structure (and some luck).

## 5. Levers ranked by expected effect

1. **Time per task and forcing an early edit** (big): attacks the 40/61 time-capped and the
   15 never-edited tasks. Limit: the whole run must fit in 12 h, so 8 min x 120 tasks only
   works because most tasks finish early. 12B was faster but its 10/120 run timed out.
2. **Starting from a stronger base** (big): the public bundle family scores 0.12-0.24 vs our
   0.10-0.17.
3. **Thinking budget** (unknown, probably medium): 4096 vs our 512, untested in isolation.
4. **Prompt wording tweaks** (small, below noise): six tries, none measurable.

## 6. How to test the next change

- Change ONE thing on top of the best base, and say beforehand which failure group it targets.
- Look at the per-task logs for that group (did the never-edited tasks now edit? did hung
  repros stop?), not only the total count; the mechanism is visible even when the total is noise.
- Prefer changes expected to move 5+ tasks; 1-2 tasks is invisible on both dev and Kaggle.
- Keep the 0.17 bundle as one final selection until something beats it on Kaggle.

## 7. Next after flexonafft-022 scores

- If it beats 0.17: tick it as a final selection, then add our hung-repro `timeout` rule on top
  (targets the 3 hung tasks) as the next one-change test.
- If it does not: it is still the stronger base on average (public evidence); the next test is
  its time/call limits with our prompt, to separate "limits" from "prompt".
