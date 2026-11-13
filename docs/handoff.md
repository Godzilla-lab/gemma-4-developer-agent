# Handoff: Gemma 4 Developer Agent competition (state on 2026-11-13)

This file is written for a model or person with no prior context. It says what the task is, how many
hidden tasks we solve, what made the count go up or down, why, and what is queued next.

## 1. The task

- Kaggle competition "Google - The Gemma 4 Developer Agent Competition" (slug `gemma-4-developer-agent`).
  Team: Godzilla1215. Deadline 2026-12-02. Team-merge deadline 2026-11-25. Two final selections.
- We submit a zip with four text files, not code that runs a model ourselves:
  `agent.yaml` (model + tool list), `configs/sampling.yaml` (temperature, output cap, thinking),
  `eval_config.yaml` (time and call limits), `prompts/system.md` (the system prompt).
- The scorer runs the model `gemma-4-31b-it-qat-w4a16-ct` as a coding agent on about 116 hidden tasks.
  Each task is a real bug or feature request in a private Python repository. The agent must edit the source
  so that hidden tests pass. A task is solved or not solved; there is no partial credit.
- The public leaderboard is scored on about 58 of those tasks. The private (final) leaderboard uses the
  other about 58. One solved task = 0.017 on the score.
- Limits: one submission per day, one pending at a time, results after 15-45 hours. The whole run must
  finish in 12 hours or the submission gets no score.

## 2. What we cannot know

Kaggle returns ONE number per submission. We never see which hidden tasks were solved, the agent's
trajectories on them, or the hidden repositories. So "how we solved task X" cannot be answered for the
hidden set. Everything below about mechanisms comes from (a) score changes between bundles, (b) our own
runs on 61 public practice tasks in October, (c) reading the harness source, (d) other teams' forum posts.

## 3. How many tasks we solve

| Bundle | Public score | Tasks solved (of 58) |
|---|---|---|
| Our early bundles (Sep) | 0.05 - 0.10 | 3 - 6 |
| + thinking on, 6-min cap, no sub-agent, 4 prompt rules ("rules") | 0.17 | 10 |
| Public "0.24" notebook, 8-min cap, unchanged ("public024") | 0.15 | 9 |
| public024 + test output piped through `tail` ("tail") | **0.20** | **12** |
| tail + short output for every command ("vis") | **0.20** | **12** |
| vis + run the whole test file ("p2p") | 0.13 | 8 |
| vis + check loosely matched edits ("editcheck") | 0.17 | 10 |
| vis + 9-min cap ("vis9") | error (run exceeded 12 h) | - |

Best: 12 of 58 (0.20). Leaderboard on 2026-11-10: one team at 0.29 (17 tasks), 11 at 0.24 (14),
74 at 0.22 (13), 416 at 0.20 (12), median 0.15 of 5,250 teams.

**Noise.** The same bundle scores differently on different runs: about +-2 tasks. Other teams report one
bundle scoring 0.20, 0.18, 0.17, 0.17, 0.17, 0.13. About 67% of tasks flip between identical runs, 23% are
never solved, 10% always solved. A difference of one or two tasks between two bundles proves nothing.
Our true level is about 11 tasks (0.19).

## 4. How the agent solves a task (the winning bundle)

Config: 8 minutes and 28 tool calls per task, 240 s command timeout, 80 turns, temperature 0.2,
top_p 0.95, max_output_tokens 8192, thinking budget 4096 with thoughts kept, one agent, no sub-agents,
no skills, no fine-tuned adapter. Tools: run_command, read_file, edit_file, write_file, get_status,
submit_patch.

The prompt gives a call plan:
1. Read the issue and list the exact names, messages, types and edge cases it mentions.
2. Calls 1-8: find the code with `git grep` and read about 40 lines around it.
3. By call 12: make an edit in the source, even a best guess (an unedited tree always scores zero).
4. Run ONE related test file with `-k keyword`, ending in `2>&1 | tail -n 40`; read the result; fix once.
5. `git status --short && git diff`, remove stray files, call `submit_patch`.

## 5. What made the score go up, and why

| Change | Effect | Why |
|---|---|---|
| Thinking turned on | 0.09 -> 0.12-0.13 | The model reasons before each action. Others measured 48 vs 23 of 129 tasks locally. |
| 8 minutes per task (not 4-7) | lower caps scored 0.13-0.17 | Time is the binding limit: at ~35 tokens/s the agent gets about 17,000 output tokens per task, and 40 of 61 practice tasks ran out of time. |
| A fixed call plan with "edit by call 12" | part of the 8-min base | 15 of 45 practice failures found the right file and never edited. |
| **`2>&1 \| tail -n 40` on test runs** | **0.15 -> 0.20** | The harness keeps only the FIRST 5,000 characters of command output. pytest prints the failing assertion and the pass/fail summary at the END, so the agent could not see why its fix failed. `tail` keeps the end. Three bundles with it scored 0.20, 0.20, 0.17; three runs of the base without it scored 0.15, 0.17, 0.17. Real gain about 2 tasks. |

The pattern: the one clear win gave the agent information it was missing, at no cost in time.

## 6. What did not work, and why

| Tried | Result | Why |
|---|---|---|
| Rewording the prompt (about 16 bundles) | no change | The model already follows the advice it can follow; wording does not add time or information. |
| Thinking budget 512/1024/2048/4096, temperature 0.2 vs 0.3, 36 calls instead of 28, command timeouts | no change | Inside the noise. Other teams found the same. |
| Shorter time caps (4-7 min) | worse | Fewer steps on the scarcest resource. |
| Running the whole test file after each edit | 0.13 (worse) | Each run takes up to 150 s of 480 s and prints unrelated old failures that the agent then chases. |
| Checking loosely matched edits with py_compile + diff | 0.17 (no gain) | The case is too rare to move 3 tasks. |
| Edit-failure fallback rules, escape advice, stacking many fixes at once | 0.05 - 0.13 | Extra rules cost attention and invite wrong rewrites. |
| 9 minutes per task; no time cap; the 12B model; skills | no score | The run passes 12 hours, or skills break on the scorer. 8 minutes is the ceiling. |
| Sub-agents, code-graph tools, fine-tuned (LoRA) adapters | no gain for anyone | Sub-agents share one clock; graph tools return little; adapters slow decoding 11-30%. |

## 7. Why most tasks are still not solved

From 45 failed practice tasks: 24 edited the right file with a wrong fix (patch too narrow: median 6 changed
lines vs 15 in the reference fix; wrong function in 16 of 24), 15 opened the right file and never edited,
6 never found the file. The right file is usually found by call 2; the first edit comes around call 12.

Scorer facts that explain lost tasks:
- Above about 14,000 tokens the conversation is compacted and the summary DROPS all tool calls and results;
  only the model's own reasoning text survives. The agent then restarts or repeats itself.
- If prompt + max_output_tokens exceeds 32,768 tokens the request is rejected and the task gets an empty
  patch, even after a correct edit.
- 20-43% of `edit_file` calls are rejected in other teams' traces (an argument is lost when the text
  contains a backtick). They cost time, not calls.
- Only the last `submit_patch` counts. Edits to test files, pyproject.toml, setup.cfg, tox.ini are reset.
- Without a time limit the same model solves 36-50% of public tasks. The model is able; it runs out of time.

## 7b. What other teams report on the forum (about 340 threads read on 2026-11-13)

Thread numbers are Kaggle discussion ids. Most results are local, single runs: treat them as hints.

**Nobody above 0.20 has described their method. No public bundle is verified above 0.20.**
The public "0.22" and "0.24" notebooks score 0.15-0.17 when other people run them (758969, 757588).
The #1 team (Yurnero, 0.29, a Kaggle Grandmaster) posted one technical line: "Have you tried measuring how
much time your model spend on locating vs actually editing?" (751596).

**Problems teams are facing**

| Problem | What they saw | Thread |
|---|---|---|
| Score noise | Identical zips: 0.17 then 0.12; 0.22 / 0.17 / 0.15; 0.18 then 0.01; 7 to 13 tasks of 58 | 758969, 750350, 750521, 751596 |
| Running out of time | A third of runs hit the 8-min cap; 25% hit a 7-min cap; 35% use all 28 calls | 751596, 750974 |
| 12-hour limit | 8 min / 28 calls sometimes times out the whole run; scored runs took 8.9-11.9 h; an overrun gives no score at all | 752017, 748618, 750350 |
| Right place, wrong fix | 18 of 41 failures edited within 20 lines of the real fix but got it wrong; 11 found the file and never edited | 751596 |
| Memory loss | History is compacted at 14,336 tokens; the summary drops tool calls and results, so the agent restarts or repeats its last call | 747186, 754783, 744794 |
| Context overflow | prompt + output cap over 32,768 tokens is rejected; 44 of 44 overflowed sessions ended with an empty patch, 14 after a good edit | 744692, 745977 |
| Failed edit calls | 20-43% of edit_file calls rejected (text with a backtick loses an argument); up to 51 failed calls in a row on one task | 747923, 748323, 756051, 758968 |
| Loops | Same command run 46-69 times despite a "never repeat" rule | 745774 |
| Local tests mislead | Only 68 of 129 public practice tasks are valid locally; local rank did not predict hidden score ("tied at 28/74 locally, scored 0.17 and 0.10") | 756400, 751973 |
| Silent scorer failures | A zip that scored 0.17 scored 0.00 the next day with no error | 743683 |

**What teams tried, and the result**

| Tried | Result | Thread |
|---|---|---|
| Thinking on / off | on: 48 of 129, off: 23 | 746250, 752671 |
| Keeping thought summaries (include_thoughts) | on: 48, off: 35 | 746250 |
| Thinking budget 2048 / 4096 / 6144 | 50 / 48 / 48 (no difference) | 746250, 755066 |
| Temperature 0, 0.2, 0.4, 1.0 | 47 / 48 / 51 / 51 of 129; 13 vs 17 of 31; tied elsewhere (weak, maybe slightly better at 1.0) | 746250, 747696, 755066 |
| More tool calls (40, 60, 100) | no gain, more timeouts | 758969, 747696, 748168 |
| Fewer tool calls (25) | 14 fewer tasks solved | 746250 |
| Command timeout 100-300 s | no effect | 747857 |
| Re-running the whole test file | whole submission timed out | 752017 |
| Forcing earlier edits | rules "mostly ignored"; a tuned adapter that edited early still scored 0.12. Solved runs do edit earlier (106 s vs 183 s) | 752848, 758968, 749198 |
| Fixing the edit_file argument bug | bad calls gone, solve count unchanged | 758968, 747923 |
| Replacing edit_file with shell edits | worse (9 vs 12 of 31) | 747696 |
| Sub-agents, two-stage pipelines | 0.03-0.10; stages share one clock and re-read the history | 754636, 750350 |
| Skills (custom tool scripts) | 0.00-0.05; work locally, fail on the scorer | 750350, 758547, 758854 |
| Code-graph tools | 32 vs 34 of 68 (no help); 140 of 142 search calls returned nothing | 756400, 745220 |
| Fine-tuned (LoRA) adapters | 31-37 vs 38 of 98 prompt-only; 0.06-0.17 on the board; 11-30% slower | 751596, 755677, 749191 |
| The smaller 12B model | fewer tasks solved, writes 2-3x more tokens, run did not finish | 750974 |
| Stronger models in the same harness | 58-59 of 124 vs Gemma 54: the limit is the setup and time, not the model | 747168 |

**Facts about the scorer learned from the forum**
- Speed: 33-35 tokens/s, about 10 s per model call, about 8,100 output tokens per task (750974).
- A budget warning ("Finalize your edits") is injected when 10 calls remain, i.e. at call 18 of 28 (749198).
- The scorer's own test run has a fixed 300 s timeout (748428). Patch checking (~2 h) is outside the 12 h.
- Hidden tasks come from private repos not in the practice set; each was checked to pass with its reference
  fix; they were chosen so a strong commercial model solves them or misses by one assertion (748428, 747248).
- Calling a tool not declared in agent.yaml could end the task with an empty patch (745028); keep the three
  graph tools declared and tell the model not to use them.
- Packaging traps: a stale second agent.yaml in the zip, directory entries in the zip, or a badly named
  skill each waste a submission (758969, 752282, 758854).

**What this means.** Every team hits the same wall: 8 minutes of a slow model, a memory that gets wiped,
and a noisy board. No one has found a large gain. Small real gains come from saving time or keeping
information (our `tail` fix; the queued cap4k and notes target the overflow and memory-loss rows above).

## 8. What is queued (one submission per day, starting 2026-11-14)

All are the tail base plus one change:

| # | Name | Change | Targets |
|---|---|---|---|
| 1 | testread | Before editing, read ~30 lines of the existing tests that call the target function | wrong fix in the right file |
| 2 | cap4k | max_output_tokens 8192 -> 4096, thinking 4096 -> 2048 | runaway turns (one can burn 3.5 of 8 min) and context overflow |
| 3 | notes | Start each step's reasoning with a 1-2 line recap (file, edit, last test result) | memory loss at compaction |
| 4 | earlyedit | First edit by call 6 instead of 12; up to 3 test-and-fix rounds | reading too long before editing |
| 5 | vis-r2 | no change (a fresh run of the base) | measures the base again |

Estimated odds over these five runs: about 75-80% that one beats 0.20, about 50-60% that one reaches 0.24,
about 3-9% that one reaches 0.29. Most of that comes from taking five more runs, not from the ideas.

## 9. Rules for whoever continues

1. One change per bundle, on the best base. Say which failure group it targets before submitting.
2. Prefer changes that give the agent missing information or save time. Do not reword advice.
3. Never raise the time cap above 8 minutes or add skills, sub-agents or adapters.
4. A single score within 2 tasks of the base is not evidence. Confirm a gain with a second run.
5. Pick the two finals by best average level (currently tail and vis), not by one lucky score.
6. No GPU or local runs (user decision). Do not share code privately with other teams (Kaggle rule).

Files: `docs/playbook.md` (full record and reasoning), `docs/experiments.md` (every submission),
`submission_public024_tail/` and `submission_public024_vis/` (the two best bundles).
