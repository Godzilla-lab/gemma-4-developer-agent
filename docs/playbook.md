# Playbook: everything we tried, what it taught us, what to test next (2026-11-11)

Read this before building ANY new submission. It replaces guessing with the record of 40 Kaggle
submissions (docs/experiments.md), the harness source reading (research/05_official_harness.md)
and the dev-log failure analysis (docs/research_2026-10-23_where_rules_loses.md).

---

## 1. Facts about the score (do not re-learn these)

| Fact | Evidence |
|---|---|
| Public LB = ~58 hidden tasks, 1 task = 0.017. Private LB = the other ~58. | forum 756438, D744258 |
| The same zip resubmitted by US returns the same score. A confirm-resubmit tells nothing. | 5 of 5 pairs: 0.12/0.12, 0.13/0.13, 0.13/0.13, 0.17/0.17, (0.08/0.10 rerun) |
| The same CONTENT gets a different draw for a different team / any byte change. Spread is wide. | public 0.24 bundle: 0.24 for 11 teams, 0.15 for us. Forum: one bundle .20 .18 .17 .17 .17 .13 |
| The leaderboard shows each team's BEST score, so public numbers are best-of-N. | Kaggle rule |
| Our 61-task dev runs do not predict Kaggle. | best dev (18/61) got the worst Kaggle (0.10) |
| The whole run must finish in 12 h. 8 min per task fits; 9 min does not. | vis9 error; flexonafft 8 min errored once, fit 3 times |
| A task that crashes (context overflow, KeyError in prompt braces) scores 0 even with a patch. | harness agent_runner.py:799 |
| Only the LAST submit_patch counts; with no submit the working-tree diff is graded. | execution.py:81-94, agent_runner.py:758-795 |
| Each command's output is cut to the FIRST 5,000 chars; failed commands send it twice. | execution.py:49-62 |
| Grading runs the hidden tests AND every existing test in the touched test files (median 51 P2P tests). | verification.py, SWE-bench stats |
| Hidden tests always extend an EXISTING test file (45/45 dev failures). | where_rules_loses.md |

## 2. Catalog of everything tried, by outcome

### WORKED (keep in every future bundle)
| Change | Score | Why it worked |
|---|---|---|
| 8 min / 28 calls / 240 s / thinking on (public flexonafft base) | base | more time per task; time is the binding constraint (40/61 dev tasks hit the cap) |
| Test runs end with `2>&1 \| tail -n 40` | 0.15 -> **0.20** | agent can now SEE the test result (it was cut by the 5k limit) |
| Same + every command under the 5k cut (vis) | **0.20** | holds the gain; extras too rare to show |
| Thinking on (vs off) | 0.09 -> 0.12-0.13 | model reasons before acting |
| Dropping the analyzer sub-agent | 0.13 = 0.13 | same score, simpler, fewer no-edit timeouts |

### NO EFFECT (inside noise; do not spend a slot on these again)
| Change | Scores |
|---|---|
| Prompt rule wording: "edit by call 12", edit/verify loop, budget wording | 0.13, 0.12, 0.13 |
| One-line rules: parallel impls, /tmp scratch, git status cleanup (tested alone at 7 min) | 0.13, 0.13, 0.13 |
| Thinking budget 512 / 1024 / 2048 / 4096 | 0.13 / 0.12 / 0.10, 0.15 / base |
| Temperature 0.2 -> 0.3 | 0.15 |
| Tool calls 28 -> 36 | 0.17 (= base) |
| timeout on repro/test commands | 0.13, 0.15 |
| "max 3 experiment scripts before the first edit" | 0.12, 0.10 |
| Harness-fact fixes alone (graph tools out, reset-file warning, last-submit rule) | inside vis 0.20, no extra gain |
| Check loosely-matched edit_file results with py_compile + diff (editcheck) | 0.17 vs 0.20 |

### HURT (never again)
| Change | Score | Why |
|---|---|---|
| Cutting time per task (8 -> 7 min, 6 min, 4-5 min caps) | 0.13-0.17 vs 0.20-0.24 | fewer steps on the binding constraint |
| Stacking several prompt fixes at once on a working base | 0.05 (from 0.10) | each rule costs attention/tokens |
| JSON-escape advice sentence | 0.06 | confused edits |
| Edit-failure fallback rules (python str.replace after failures) | 0.05, 0.13; forum team also lower | invites rewriting, wrong edits |
| Temperature 1.0 (with other changes) | 0.06 | sloppy tool calls |
| Run the WHOLE test file to verify (p2p, no -k/-x) | 0.13 vs 0.20 | each run can take up to 150 s of the 480 s budget, and the output shows unrelated pre-existing failures the agent then tries to fix. Lesson: extra information must be cheap AND relevant; noisy or slow information costs more than it gives |

### CRASHED (no score)
| Change | Error | Lesson |
|---|---|---|
| No time cap at all | > 12 h | always cap |
| code_search skill on analyzer | 0.00 / > 12 h | skills and sub-agent tools blow time and context |
| 12B model at 6 min | > 12 h | a faster model does not shorten a capped run |
| 9 min per task | > 12 h | 8 min is the ceiling |
| Overall compute (35 calls / 45 turns, early) | compute exceeded | keep the 28-call / 80-turn limits |

## 3. The mistakes in OUR process (the "loop")

1. **Rewording the prompt.** 16+ bundles; none moved the score. The model already gets the advice.
2. **Reading one score as signal.** A +-0.04 swing is a single draw; we chased it for three weeks.
3. **Cutting time to be safe.** Every shorter cap scored lower. Time is the scarcest resource.
4. **Stacking many changes.** When it drops, we cannot tell which change did it.
5. **Trusting dev runs** (61 tasks, noisy, different from the hidden set).
6. **Resubmitting an identical zip to "confirm".** It returns the same number for us.
7. **Ignoring the 12 h limit** (uncapped, skills, 12B, 9 min): a crash is a lost day.

## 4. How the agent actually spends a task (the model to reason from)

- **Budget:** 8 minutes, 28 tool calls. The 31B model decodes about 35-39 tokens/s, and about 90% of
  output is thinking. A turn with 1,000 tokens of thinking costs ~25 s; a turn that runs to the
  8,192-token output cap costs ~3.5 minutes (almost half the task).
- **Where tasks fail (61 dev tasks, rules bundle):**

| Bucket | Tasks | What happens |
|---|---|---|
| Right file, wrong fix | 24 | patch too narrow (median 6 lines vs gold 15.5); 16/24 changed a different function than gold; 6 missed a second file; failures are AssertionErrors (behaviour wrong) |
| Opened right file, never edited | 15 | read the gold file in calls 1-3, then looped on scripts until time ran out |
| Never found the right file | 6 | localisation miss |
| Hung command | 3 | repro waited on stdin / infinite loop |

- **What the grader checks that the agent does not:** the hidden tests are added to an EXISTING test
  file, and every existing test in that file must still pass. The agent today runs one test with
  `-k keyword -x`, so it never sees whether it broke the other ~50 tests the grader will run.
- **What the agent cannot see:** the end of long output (fixed by tail), whether edit_file applied
  the edit exactly (it silently falls back to whitespace-flexible/regex matching and re-indents,
  reported only in the `strategy` field), and how the existing tests call the API.

The one lever that worked (tail) was **giving the agent information it was missing**. The next
variants follow the same rule: show the agent what the grader will check.

## 5. Checklist before building a new variant

- [ ] Is it in section 2 (tried) already? If yes, stop.
- [ ] Does it give the agent information it lacks, or remove wasted time? (Not: advice, wording, a setting.)
- [ ] Which failure bucket in section 4 does it target, and roughly how many tasks?
- [ ] Does it keep 8 min / 28 calls / 240 s and stay inside 12 h?
- [ ] Exactly one change on top of the current best base (vis).
- [ ] Expected effect >= 3 tasks (0.05), otherwise one draw cannot see it.

## 6. Next variants (all new, all on the vis base, one change each)

| # | Name | Change | Targets | Why it is not a repeat |
|---|---|---|---|---|
| 1 | ~~**p2p**~~ (0.13, HURT) | Verify by running the WHOLE existing test file the grader will use (`pytest tests/test_x.py -q 2>&1 \| tail -n 40`), not just `-k keyword -x`; one sentence says why | right file, wrong fix (24): shows the agent the existing tests its fix breaks or misses, the same ones the grader runs | new information channel, same class as tail; earlier tries changed *advice*, never *what the test run shows* |
| 2 | ~~**editcheck**~~ (0.17, no gain) | After each edit_file whose result `strategy` is not `exact`, run `python -m py_compile FILE && git diff FILE \| head -n 60` and fix | right file, wrong fix: silent re-indented / mangled edits | the failed edit rules were about *retrying failed* edits; this is about *seeing* edits that "succeeded" wrongly |
| 3 | testread (later) | Before editing, read the existing tests for the target function (hidden tests extend that file) | wrong fix + no-edit | weaker evidence (opened-rate 56% passes vs 47% failures); only if 1 works |

After 1 and 2 score: combine the ones that held 0.20+ into one bundle and pick the final two from
the bundles with the best average, never from a single high draw.

### Built 2026-11-11
| Bundle dir | sha256 (12) | Queue |
|---|---|---|
| submission_public024_p2p | 3b731b5e9203 | 1st (2026-11-12) |
| submission_public024_editcheck | 4b493244a796 | 2nd |

## 7. Round-2 analysis (2026-11-13, after tail/vis/vis9/p2p/editcheck)

| Bundle | What it showed the agent | Cost per use | Score |
|---|---|---|---|
| tail | the END of test output (result + failing assert) | ~0 s, 0 calls | **0.20** |
| vis | the end/first part of every other command | ~0 | 0.20 (no extra) |
| p2p | every existing test in the file | up to 150 s + unrelated failures | 0.13 |
| editcheck | whether a loose edit compiled | +1 call, only on rare loose matches | 0.17 |
| vis9 | more time | blew the 12 h limit | error |

**Rule from this round:** the information that helps is (1) about the task itself, (2) almost free in
time and calls, (3) not noisy. tail met all three. p2p failed (2) and (3). editcheck was cheap but
targets a rare event, so it cannot move 3 tasks.

**Final selections:** vis + tail (both 0.20, both inside 12 h). Ticked by the user on Kaggle.

**Next variant: testread** (sha 68e133eb7aef, vis + one cheap step). Before editing, one call:
`git grep -n NAME -- tests/ test/ testing/ | head -n 15`, then ~30 lines around one hit. It shows how
the existing tests call the function the agent is about to change. The hidden tests are added to that
file in the same style (45/45 dev failures), and the biggest failure group is wrong behaviour in the
right file (24/61: wrong names, arguments, return or error types). Cost: 1 call, a few seconds, short
output. Not a repeat: p2p RAN the whole file (slow, noisy); this only READS 30 lines.

**After testread, honest outlook:** if it does not beat 0.20, the remaining levers need things we do not
have (more time per task is capped by 12 h; model change/LoRA needs GPU and the adapter path is
reported broken, research/08). Then the best use of the last slots is not more variants but keeping
vis + tail as finals.

## 8. Deep analysis of tail and vis (2026-11-13): what 0.20 really means, and how 0.29 can be beaten

**Names.** tail = the Unix `tail` command (keep the LAST lines of output). vis = "visibility" (same
idea applied to every command).

**Scores as task counts (58 public tasks):** 0.13 = 8, 0.15 = 9, 0.17 = 10, 0.20 = 12, 0.24 = 14, 0.29 = 17.
tail and vis each solved 12; the unchanged base solved 9.

**How strong is the evidence that tail helps?** Suggestive, not proven.
- Draws of the 8-min public base WITHOUT tail: 0.15 (us), 0.17 and 0.17 (another team, forum 758969,
  same "0.22" notebook). Mean ~0.16 = 9.5 tasks.
- Draws WITH tail: 0.20 (tail), 0.20 (vis), 0.17 (editcheck). Mean ~0.19 = 11 tasks.
- Gain ~ +1.5 to +2 tasks. Forum noise studies (758954, 758969): identical runs differ by 1-3 tasks, and a
  real 2-task gain is ranked the wrong way 11-20% of the time with one run each. Three draws vs three draws
  all pointing the same way is decent evidence, but the true gain is ~2 tasks, not 3.

**What the leaderboard numbers are.** The public "0.22" and "0.24" notebooks score 0.15-0.17 when other
people run them (us: 0.15; forum 758969: 0.17, 0.17). So 0.22/0.24 are the best of several draws of a
~0.16-0.17 agent. The leaderboard shows each team's maximum.

**Odds of a high draw by chance** (binomial, 58 tasks; real spread is somewhat narrower, so these are upper
estimates):

| True level | P(one draw >= 0.24) | P(one draw >= 0.29) | P(>= 0.29 at least once in 19 draws) |
|---|---|---|---|
| 0.17 | 10% | 1.4% | 24% |
| 0.19 (tail family) | 20% | 3.8% | 52% |
| 0.21 | 33% | 8.5% | 82% |
| 0.23 | 47% | 16% | 96% |

So the 0.29 at #1 (one team, set 2026-10-29, never repeated) is most likely a top draw of a ~0.19-0.21
agent, or a modestly better agent. It does not require a 0.29-level agent.

**Why the ceiling is low for everyone.** Without a time cap the same model solves 36-50% of public tasks
(forum 758218: 47/129; 756400: 34/68 valid). With the scorer's speed and the 12 h limit it gets 8 minutes
= roughly 17,000 output tokens per task, and most tasks hit the cap. The model is good enough; it runs out
of tokens. vLLM speed is fixed by the host (758972). That is why wording never helped and why only
"waste fewer steps / see the answer sooner" changes (tail) moved anything.

**Two ways to beat 0.29.**
1. Raise the true level. Every +0.02 roughly doubles the chance of a 0.29 draw. Only changes that save
   tokens or give missing information qualify (testread queued; next candidate: a hard cap on runaway
   turns via max_output_tokens, since one 8,192-token turn burns ~3.5 of the 8 minutes).
2. Take more draws of the best config. Any byte change gives a fresh draw; the public board keeps the
   max. This raises the public rank only. The private score of each submission is already fixed by its own
   run, so final picks should be the bundles with the best expected level (tail family), not the luckiest.

## 9. Queue from 2026-11-14 (user approved 2026-11-13: testread, then alternate idea / fresh draw)

| Order | Bundle dir | sha256 (12) | What | Route |
|---|---|---|---|---|
| 1 | submission_public024_testread | 68e133eb7aef | vis + read existing tests before editing | raise level |
| 2 | submission_public024_cap4k | 73bb56e7b492 | vis + max_output_tokens 8192 -> 4096 and thinking_budget 4096 -> 2048 (coupled: thinking must fit under the output cap). A runaway turn now costs at most ~110 s instead of ~3.5 min of the 8. | raise level |
| 3 | submission_public024_vis_r2 | 95615fec09f0 | vis + one trailing newline in the prompt (fresh draw of the best config) | more draws |

Note on cap4k: thinking 2048 alone scored 0.15 vs 0.17 at 7 min (inside noise). The new part is the
hard output cap. Risk: a large single edit/write_file over 4,096 tokens gets truncated; the harness
then nudges the model to split the edit.

## 10. Hint from the #1 team and the earlyedit variant (2026-11-13)

Yurnero (samson8, Competitions Grandmaster, 0.29 set 2026-10-29) posted three comments in this
competition. The only technical one (2026-10-22, thread 751596): "Have you tried measuring how much time
your model spend on locating vs actually editing?" The team they asked answered: right file by call 2,
first edit at call 12-13 (10 of 28 calls spent reading), 11 of 41 failures found the file and never
edited, a third of runs hit the 8-min cap. Same picture as our logs. Inference (not stated by Yurnero):
their gain came from shortening the reading phase and spending the budget on edit/test rounds.

**earlyedit** (submission_public024_earlyedit, sha 5277204ad373) = vis with the call plan moved:
locate in calls 1-3, first edit by call 6 (was 12), calls 7-20 test/correct, verify up to 3 rounds
(was "fix once, rerun once"). Not a repeat of rules-edit12 (0.13): that bundle had no call plan and no
tail, so extra test rounds were blind; here each round shows the real result.

Queue order from 2026-11-14: testread, cap4k, earlyedit, vis_r2.

## 11. Whole-forum sweep (2026-11-13, ~340 threads, 175 opened by three readers)

Nobody above 0.20 describes their approach publicly. No public config is verified above 0.20.

**New harness facts that matter to us**
1. **Compaction wipes tool history.** At 14,336 tokens (interval 5) the scorer summarises the conversation
   and the summary keeps only text parts: tool calls and tool results are dropped ("Task assigned, but no
   actions or code changes have been made yet"); the agent then starts over or repeats its last call
   (747186, 754783, 744794). The model's reasoning text is kept. Not configurable.
2. **Overflow arithmetic.** vLLM rejects any request where prompt + max_output_tokens > 32,768, and an
   overflow gives an empty patch even after a good edit (744692: 44 of 44 overflowed sessions empty, 14 after
   successful edits; ~12% of sessions). With max_output_tokens 8192 the prompt may not pass 24,576; with
   4096 it has 28,672. Thinking counts against max_output_tokens (755066).
3. **Undeclared tools.** The task message advertises the three graph tools whether or not agent.yaml
   declares them; calling an undeclared tool ended the task with an empty patch (745028, Oct 1). Host said a
   fix was coming (Oct 7); status unconfirmed. vis removed the declarations AND the "never use" line.
   => All queued bundles were rebuilt with the tools declared and the "never use" line restored (as in tail).
4. **edit_file argument loss.** 20-43% of edit_file calls are rejected in several teams' traces: the model
   closes a string with a backtick and old_string vanishes (root cause: template sorts arguments, 758968).
   Rejected calls do not count toward the call cap but cost time. Fixing it removed the bad calls but did
   not raise solves for two teams.
5. **Whole-file test reruns time out on the scorer** (752017: +5% locally, Notebook Timeout live). Matches
   our p2p 0.13.
6. Budget warning ("Finalize your edits") fires when 10 calls remain, i.e. call 18 of 28 (749198).
7. Scorer pytest timeout is a fixed 300 s, independent of our timeout_seconds (host, 748428).
8. Speed: 33-35 tokens/s, ~10 s per model call, ~8,100 output tokens per task (750974).
9. Hidden tasks were filtered so a strong commercial model with a simple config solves them or misses by
   one assertion (host, 748428). Task mix from 200+ runs: ~67% flip between runs, 23% never solved, 10%
   always solved; sigma ~2 tasks of 58 (753524).
10. Leaderboard on 2026-11-10: 0.29 x1, 0.24 x11, 0.22 x74, 0.20 x416, 0.17 x964, median 0.15 of 5,250 teams.

**What others measured (mostly local, single runs)**
- Thinking on and include_thoughts true are both worth a lot (48 vs 23 and 48 vs 35 of 129). We have both.
- Thinking budget, top-p, command timeout, more tool calls, sub-agents, skills, LoRA: no gain or worse.
- Temperature 1.0 was equal or slightly better than 0.2 in three local studies (51 vs 48 of 129; 17 vs 13 of
  31; 12 vs 11 of 21). Weak. Candidate for a later slot.
- Early edit: solved runs make their first edit at ~106 s vs ~183 s in failed runs, and tasks edited by call
  12 solve far more often (31/47 vs 11/33 later). But prompt rules to edit earlier "were mostly ignored",
  and a LoRA that forced early edits still scored 0.12. "The open problem is a correct edit, not an early one."

**New variant: notes** (submission_public024_notes) = restored base + a MEMORY rule: begin the reasoning of
every call with 1-2 lines of what is known (target file and lines, edit made, last test result), because
only reasoning text survives compaction. Targets fact 1. Untested by anyone on the forum.

**Queue (rebuilt 2026-11-13, all with graph tools declared + "never use" line):**

| Order | Bundle | sha256 (12) |
|---|---|---|
| 1 | testread | cf16af560e7f |
| 2 | cap4k (fact 2 supports it) | 993bbd31e536 |
| 3 | notes | 8a182de8fe1f |
| 4 | earlyedit | 5ae8efd37db5 |
| 5 | vis_r2 (fresh draw of the restored base) | 9b36098c6e2a |

The shas in sections 9 and 10 are superseded by this table.

## 12. New variants on what works (2026-11-25, user: "ignore what does not work")

Rule kept: only changes that SHOW the agent something it cannot see, at ~0 cost in calls and time.
All on the vis base (submission_public024_vis_r2), 8 min / 28 calls.

| Order | Bundle | sha256 (12) | Hole it closes |
|---|---|---|---|
| 1 | tbshort | d06008663fd6 | tail -n 40 keeps the END of pytest output, but pytest prints the warnings summary there and its default long traceback prints every frame's full source. Checked locally: on a 6-frame failure with warnings, the last 40 lines held the error but not the test line or call chain (28 of 40 lines were warnings). `--tb=short --disable-warnings` fits test line + whole chain + assertion diff in 27 lines. `--disable-warnings` only hides the summary; warning filters (e.g. filterwarnings=error) still apply. |
| 2 | clock | 7cb0606ac567 | The agent never sees time. It gets a call warning at 10 calls left, but the 8-min cap is what runs out (a third of runs). `get_status` is free in calls and returns time_seconds_remaining; prompt says call it after the first edit and after each test run, wrap up under 120 s. Cost ~10 s per check. |
| 3 | tbclock | 3091021fe9ef | both, only meaningful if 1 and 2 each hold >= 0.18 |
| 4-5 | vis-r4, tail-r3 | - | fresh draws if slots remain |

Final picks stay tail + vis unless a new bundle scores >= 0.20 (then it joins the best-mean comparison).
