# 09 · What the Sep 30 scorer update changed, and what scores since (2026-10-02)

Sources: forum topics (D = `https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/<id>`),
a diff of wheelhouse dataset v25 vs v28 (`metric/gemma-4-developer-agent-wheelhouse`, v28 = 2026-09-30 20:33 UTC),
leaderboard via `/api/v1/.../leaderboard/view` + `/api/i/competitions.TeamService/GetTeam` (gives each team's
`publicLeaderboardSubmissionId`). Ids above ~56715000 were submitted after the update.

## 1. What changed (code diff + staff confirmations)

No changelog post exists. Staff confirmed the fixes in replies only:
- D744794 (ryanholbrook, 10-01 14:51): "KV-cache, double-encoded tool output, thoughts dropped, and thinking_budget /
  seed not sent are all fixed in the latest wheelhouse." Also: "Now vLLM will set its LoRA params dynamically".
- D744354: "Yes, this is unambiguously a bug. The fix should be in the current wheelhouse." No rescoring of old subs
  ("due to compute constraints, we won't be able to rescore all existing submissions").
- D744272 (10-01 17:53): "The latest wheelhouse should have this fixed." D744566 (09-30 19:59): "The most recent
  wheelhouse dataset should have the patches." D744678 (read_file int/str crash): "The fix should be in the current wheelhouse."

What the v25 -> v28 diff actually does (adk_submission 0.2.11 -> 0.2.12, swegemma 0.2.7 rebuilt; google-adk/vLLM unchanged):
1. **Tool output: double JSON -> single JSON.** Every swegemma tool now returns `parse_tool_response(...)` (a dict),
   so ADK no longer wraps it as `{"result": "<json string>"}`; LiteLLM `_safe_json_serialize` dumps it once
   (`ensure_ascii=False`). The model now sees `"content": "def f():\n    return \"x\""` (one escape level) instead
   of `\\\"` / `\\n`. Option 1 of D744272, not the raw-text option. Caution, D744272 (adesolanke, 30 fixed edit
   contexts, T0.2): edit_file failure rate 22% with double JSON, **62% with one level of JSON**, 0% with raw text.
   An `'unescaped'` edit strategy was added to the `EditResult` Literal but nothing uses it.
2. **Reasoning persistence** (D744354): `reasoning_content` mirrored into `reasoning`, so prior thoughts now reach
   the next prompt. Only matters with thinking ON. kingychiu (D744354 follow-up, D745059) notes this makes context
   grow much faster; marcinstecki: "With the fix in place the agent hits compaction limits and context limits much earlier."
3. **thinking_budget now enforced**: forwarded as `extra_body.thinking_token_budget`, and vLLM starts with
   `--reasoning-config {"reasoning_start_str":"<|channel>","reasoning_end_str":"<channel|>"}` so the budget logits
   processor works. `seed` is now forwarded. `thinking_budget: 0` is now valid (= thinking off).
4. **include_thoughts:false still means thinking OFF** (D745059, kingychiu, 10-02 00:48): `include_thoughts: false ->
   enable_thinking: false -> no reasoning generated`; there is no "think but hide" mode. Our bundle therefore runs with
   no thinking, exactly as before; fixes 2-3 do not touch us. With no thinking_config at all, nothing is sent and the
   server default (thinking on, per D744354) applies.
5. **Tool schema patch**: `any_of [T, null]` flattened so optional params (`read_file start_line/end_line`) carry a
   top-level `type` in the Gemma template; string ints are coerced (fixes the `'>' int/str` read_file crash, D744678).
6. **Graph tools capped**: search_similar_code / get_code_neighbors / get_code_subgraph now truncated to
   `max_stdout_chars` (5000) with `is_truncated` (fixes the 136k-259k char blow-ups, D744577).
7. **vLLM serving**: `--no-scheduler-reserve-full-isl`; `max_loras` = number of adapters, `max_lora_rank` = detected rank
   (more KV cache; irrelevant without adapters).

Not changed / still open: chat template (D744844, no staff reply); compaction token_threshold (D744692, staff "I will
look into it", no answer; README says 14,336); undeclared/hallucinated tool name still kills the task with empty patch
(D745028, D745052: staff "let me look into it and I'll implement something" 10-01 20:52, i.e. not in v28);
test-file reset no-op (D744825, "Addressing now"); compaction drops tool results (D744794, "I'll look into it").

## 2. Post-update scores
- Forum: no one has posted a post-update score. All 20 replies in D744807 are "Notebook Threw Exception" reports from
  the GPU outage (staff 10-01 14:45: "We had a GPU outage overnight. Resolved now"). Several were byte-identical
  re-uploads (forcewake: same zip as a 0.10, sha `e4e62d2d…`; rathko; yuchen1ghu) but none reported the rescored value.
  dariushafshar (NB `dariushafshar/gemma-4-a-16384-output-cap-refuses-long-prompts`, Oct 1 update): his 8192-cap
  version errored, "My best guess is the 12-hour limit".
- Leaderboard (team API): **25 of the top ~120 teams have their best score from a post-update submission**, e.g.
  0.15: Michael Klassen (1 sub ever, id 56750671), zegggg (1 sub, 56757266), Ty Liu (56761559), Ilia Iliev (56754367),
  Ajeya, Vivek K N; 0.13: 19 teams incl. marcinstecki (56757719), caleboleary (56759139), hertz, Haumea (1 sub).
  So the updated scorer routinely gives 0.13-0.15; the 0.12-0.15 bundle level is reachable post-update. Two
  single-submission teams at 0.15 are most likely the public romanrozen/kozykappa bundle (unverifiable).
- Nobody reports thinking ON working or helping. Public bundles (heliosli 10-01, matterhorn3838 10-01) all keep
  `include_thoughts: false`; heliosli states "include_thoughts: false disables thinking."
- Our resubmit (ref 56761383, top15-plus) scored 0.05 (3/58) and took ~11 h.

## 3. The 0.24 team
"ТониСтарк собрал реактор в яме" = solo **samson8 / "Yurnero"**, Competitions Grandmaster (rank 31, 8 gold),
Panshin AI solutions. Team API: 2 submissions, best = last = id 56764526 (10-02 03:09 UTC), i.e. post-update.
0.24 = 14/58 tasks. No posts in any of the 86 topics, no notebooks for this competition (only a 2023 notebook).
What they changed is unknown. Timing (first-ever score lands right after the reasoning/thinking_budget/escaping fixes)
is consistent with, but not proof of, a thinking-on and/or LoRA approach that only became viable with v28.

## 4. Default budgets without eval_config
Unchanged. Staff D743063: the scorer reads only `timeout_seconds, max_tool_calls, max_time_minutes, max_turns`;
"The default is no limit." swegemma `config.py` defaults are still `None` in v28; `harness/` (agent_runner,
verification) is byte-identical v25 vs v28. The promised "unfinished tasks scored 0 at 12 h" fix is still unconfirmed
(D743063 follow-ups unanswered). Our post-update run took ~11 h with no caps, so we are close to the 12 h wall.

## 5. Interpretation and recommendation
- Thinking-related fixes cannot explain our drop: include_thoughts:false = no thinking, before and after.
- The only update that touches a thinking-off bundle is the escaping change (one JSON level). That hits every team
  equally, yet ~25 teams scored 0.13-0.15 post-update, so the scorer is not broadly worse for this architecture.
- 0.05 vs 0.12-0.15 = 4-6 tasks: beyond the ±2-task noise seen for byte-identical zips. Our 5 prompt edits are the
  remaining difference, and two now point the wrong way: the "python str.replace after repeated edit failures"
  fallback was written for double escaping (the model now copies single-level escapes into the script too), and
  "make the change anyway even if the repro passes" invites wrong edits. Black Cat already saw rule additions cost
  points (0.05-0.06 vs 0.12).
- **Recommendation (one change): resubmit the byte-identical public bundle (`submission_top15/`, sha f3534769cd8c…)
  with none of our edits.** Evidence: it is the only configuration with repeated 0.12-0.15 results, single-sub teams
  hit 0.15 post-update, and it isolates whether our deltas or the scorer caused 0.05. Optionally add
  `eval_config.yaml` with only `max_time_minutes: 5.5` as a 12 h safety net only if the re-baseline run again takes >10 h.
- Next experiment after the re-baseline (unproven, plausibly what the 0.24 did): thinking ON now that thoughts
  persist and the budget is enforced, e.g. `thinking_budget: 1024`, `include_thoughts: true`, `max_output_tokens:
  8192`, plus `eval_config` `max_time_minutes ≈ 5` (thinking roughly triples generation time; dariushafshar measured
  90% of output as thinking). Risk: faster context growth vs the 14,336 compaction trigger.
