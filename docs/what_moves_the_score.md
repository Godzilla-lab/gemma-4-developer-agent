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
| public024 | exact public 0.24 bundle, 8 min, unchanged | - | **0.15** (row 37) |
| public024-tail | + test output piped through `tail -n 40` (5k output cut) | - | **0.20** (row 38), new best |
| public024-vis | tail + safe fixes + every command under the 5k cut | - | **0.20** (row 39), ties best |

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

## 8. Re-analysis 2026-11-07: why we were going round in circles

**The loop.** Since 2026-10-19 we submitted 16 changed bundles. All scored 0.10-0.17 and none
beat 0.17. Each round: tweak one line, submit, get a number inside the noise band (+-0.045),
read it as signal, tweak again. A one-line prompt change moves a task or two out of ~120; one
Kaggle draw cannot see that. We were measuring noise.

**What we got wrong.** We cut the time cap from 8 to 7 min after one 8-min error and then tested
every idea on the 7-min base. The public 0.24 notebook (honghanhhh, v8, run 2026-11-04) says
plainly: its v5 lowered the limits and scored 0.13; v6 kept 8 min / 28 calls / 240 s and scored
0.24. Our six 7-min variants scored 0.13-0.17. The cap was costing us, not the prompt.

**What the leaderboard says.** Top 20 (2026-11-07): one 0.29, eleven at exactly 0.24, eight at
0.22. Eleven identical 0.24s = the same public bundle submitted unchanged; scoring of an
identical zip is (almost) deterministic (our own resubmits matched 4 of 5 times).

**The 0.24 bundle** = our flexonafft-022 (8 min, 28 calls, 240 s, thinking 4096) plus exactly
the rules we tested one by one: test-file list adds pytest.ini/conftest.py, scratch files in /tmp,
parallel implementations, `git status --short && git diff` with cleanup. Stored as
`submission_public024/` (sha 205a677fdcbd, byte-identical rebuild of the notebook's zip recipe).

**Risk.** Our one 8-min run (flexonafft-022) errored, probably on the 12 h limit. Eleven other
teams finished the same 8-min config, so the overrun is not systematic; it is a chance event.

**Plan.**
1. Submit `submission_public024` unchanged (expected ~0.24 if it finishes). If it scores, it
   becomes final selection #1, with 0.17 rules as #2.
2. Only after that, changes big enough to be seen (5+ tasks), on the 0.24 base, never shortening
   the 8-min cap. The 0.29 team shows there is room above 0.24.
3. Stop single-line prompt tweaks: they are below what one draw can measure.

## 9. Result 2026-11-08: the exact 0.24 bundle scored 0.15 for us

The byte-identical public 0.24 zip (sha 205a677fdcbd) finished in time (no 12 h error) but
scored 0.15. Its author got 0.24 and eleven teams show 0.24. So scoring is deterministic per
*submission*, but a new submission (ours) is a new draw of the agent run, and that draw spread
is wider than we thought: 0.15 to 0.24 for the same zip. Consequence: our 0.17 is not clearly
worse than the 0.24 config; every bundle we have sits in the same 0.10-0.24 band, and the
leaderboard ranks are largely luck of the draw unless a change is large.

## 10. The first real gain: what the agent can SEE (2026-11-08 to 11-11)

| Bundle | Change | Kaggle |
|---|---|---|
| public024 | public 0.24 bundle, unchanged, 8 min | 0.15 |
| public024-tail | + test runs end in `2>&1 \| tail -n 40` | **0.20** |
| public024-vis | tail + safe fixes + every command under the 5k cut | **0.20** |
| public024-vis9 | vis + 9-min cap | **error: over the 12 h limit** |
| public024-p2p | vis + run the whole test file (no -k/-x) | **0.13**, hurt |
| public024-editcheck | vis + py_compile/diff after loose edit_file matches | **0.17**, no gain |

**Why tail worked.** The harness keeps only the FIRST 5,000 characters of each command's output.
pytest prints the answer (failing assert, error line, "N failed, M passed") at the END, so on a
failing run the agent saw the start of the traceback and never the result. It then guessed: left a
wrong fix or re-ran things. `| tail -n 40` keeps the end. Piping also makes the exit code 0, so the
harness stops sending failed output twice, which saves context. This hits the biggest failure group
(wrong fix in the right file, 24/61 dev failures). It is a fix to the agent's information, not wording.

**What vis added on top of tail** (scored the same 0.20):
1. Removed the 3 code-graph tools from agent.yaml (prompt already banned them).
2. Warning that the grader resets edits to pyproject.toml / setup.cfg / tox.ini / test dirs.
3. "Only the LAST submit_patch is graded; submit again after any later edit."
4. Rule: every output is cut at 5,000 chars; searches end `| head -n 30`, errors `2>&1 | tail -n 40`.
5. Repro run: `timeout 20 python -c '...' 2>&1 | tail -n 30`.
6. Final check: `git status --short && git diff --stat && git diff | head -n 150`.

**Why vis did not add more.** Test output was the one place the cut regularly hid the answer.
Searches and diffs are usually short already, and few tasks touch reset files or edit after
submitting, so these change about 0-1 tasks: invisible in one score. Not harmful either.
Two 0.20s in a row (both above every earlier bundle, all <= 0.17) make the tail gain look real.

**Rule learned.** Changes to what the agent can see (tool output, harness behaviour) move the score;
prompt wording, temperature, thinking budget, call limits and edit fallbacks never did (38 tries).
Time per task: vis9 (9 min) ran over the 12 h limit and got no score. 8 min is the ceiling; more time per task is not available.
