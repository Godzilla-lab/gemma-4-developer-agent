# 08 · Competitor intel (public LB, forum, public notebooks) — 2026-09-30

Sources: leaderboard CSV (`/api/v1/competitions/gemma-4-developer-agent/leaderboard/download`, 14:18 UTC),
65 forum topics, and the source of 15 public notebooks pulled via `kernels/pull`. Links are
`https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/<id>` (D) and
`https://www.kaggle.com/code/<ref>` (NB).

## 1. Public leaderboard (1078 teams, 58 public tasks, 1 task = 0.0172)

| # | Team | Score | Subs | Last sub (UTC) | Public code? |
|---|---|---|---|---|---|
| 1 | Statistical Science by Lasme (`sslasme`) | 0.17 (10 tasks) | 7 | 09-30 00:02 | none: 0 notebooks, 0 posts; profile: ML engineer @ CGI, Paris, github `lasme-ephrem`, 1 competition ever |
| 2 | Makus (`alexmartinez75`) | 0.15 (9) | 4 | 09-30 00:48 | none |
| 3 | sergiomalv | 0.15 | 6 | 09-30 00:12 | none |
| 4 | GopiPitchai | 0.15 | 2 | 09-29 00:14 | none (one 2019 notebook) |
| 5 | Gabriel | 0.15 | ? | 09-29 00:23 | none |
| 6 | Baidalin Adilzhan [dsmlkz] | 0.15 | ? | 09-29 09:03 | none |
| 7-28 | 22 teams incl. Chandan Ranjan, 暗黑AGI, Alperen ÖZ, Tarun Singhal, DoRA, Ingenhousz | 0.13 (8) | | | Alperen ÖZ (D743213): "plain YAML bundle, no adapters… differing only in the thinking settings in sampling.yaml and timeout_seconds" |
| 29-135 | 107 teams | 0.12 (7) | | | = the romanrozen bundle fork wall |
| **704** | **Godzilla1215 (us)** | **0.06 (4 tasks)** | 3 | 09-30 06:15 | |

Distribution: 0.17×1, 0.15×5, 0.13×22, 0.12×107, 0.10×183, 0.08×209, 0.06×177, 0.05×133, 0.03×49, 0.01×65, 0.00×127.
Nobody at >= 0.13 has published code or a write-up. Everything below is inferred from the 0.12/0.15 bundle
and from posts by 0.10–0.13 teams.

## 2. What the scoring public bundles actually contain

### 2a. The 0.12 / 0.15 bundle (romanrozen → kozykappa, byte-identical)
NB `romanrozen/gemma-eda-baseline-for-a-start-lb-top-1` (0.12, 168 votes) and NB
`kozykappa/top-2-gemma-eda-lb-score-0-15` (0.15) are the **same source cell for cell**; Black Cat verified
the zips by SHA-256 (`f3534769cd8c…`). Files: `agent.yaml, configs/sampling.yaml, prompts/system.md,
prompts/analyzer.md, sub_agents/code_analyzer.yaml`. **No `eval_config.yaml`, no skills, no adapters.**

```yaml
# agent.yaml
name: swe_coder
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
generate_content_config: !include configs/sampling.yaml
tools: [run_command, read_file, edit_file, write_file, get_status, submit_patch,
        agent_tool: {config_path: sub_agents/code_analyzer.yaml, skip_summarization: true}]
# NO graph tools on the coder
# sub_agents/code_analyzer.yaml  (same sampling.yaml)
tools: [run_command, read_file, search_similar_code, get_code_neighbors, get_code_subgraph]
# configs/sampling.yaml
temperature: 0.2  top_p: 0.95  top_k: 40  max_output_tokens: 8192
thinking_config: {thinking_budget: 4096, include_thoughts: false}   # thinking OFF
```
Coder prompt (~450 words, generic): hard rules (never edit tests/conftest/pytest.ini/CI; scratch in /tmp;
no installs; "Always finish by calling `submit_patch`. A careful best-effort fix beats no patch") + 6 steps
Understand → Localize (analyzer, grep -rn, read_file ranges) → Reproduce (`/tmp/repro.py`) → Fix
(`edit_file`, "Copy `old_string` verbatim… including leading indentation… strip line-number prefixes")
→ Verify (`python -m py_compile`, rerun repro, `pytest <path> -x -q -k`) → Submit (git status/diff).
Budget line: "Call `get_status` every ~8 tool calls. When less than 25% of turns or time remain, stop
exploring and go straight to Fix → Verify → Submit." "If an edit fails twice, re-read the exact lines and
retry with a smaller unique snippet."
Analyzer prompt: receives the **full issue**, answers in <=250 words:
`LOCATION: <path>:<start>-<end>  ROOT CAUSE  FIX PLAN  RELATED  TESTS  CONFIDENCE: high|medium|low`.

### 2b. Black Cat (`lucifer19/black-cat-swe-agent-pack-instinct`, 72 votes) — the only controlled ablation
| Version | Config | Public |
|---|---|---|
| v2 | one agent, default budget | 0.06 |
| v5 | one agent, 4 min · 24 calls | 0.08 |
| v6 anchor | coder + read-only analyzer, 5 min · 40 calls · 120 s, coder 4096 out, analyzer T0.1/2048 | **0.10** |
| private | one lean agent, **temperature 1.0**, lab-derived prompt rules | 0.06 |
| v8 | anchor + 100 calls · 8 min · 300 s, 8192 out, long lab-derived rules | 0.05 |
| v9 | byte-identical v6 resubmitted (noise check) | 0.10 |
Quote: "The **same archive** can land 0.03 apart, about two tasks out of roughly sixty… So a single
submission can only detect a large effect, and small differences between 0.10, 0.12 and 0.15 are partly luck."
"v8 used the same budget and token limit as the top bundle and scored 0.05. What remained different was our
long list of lab-derived rules: mandatory short reads, a special search idiom, repro limits, and no-repeat
rules… A 31B model without thinking appears to do better with a short, clean workflow and room to work."
File-diff table vs top bundle: top = no eval_config (scorer defaults 100 calls · 60 min · 300 s), 8192 out,
"Short and generic: six steps, about 450 words", six tools + analyzer, no graph tools on coder; analyzer
"Receives the full issue text; may use search_similar_code; same sampling as the coder".

### 2c. Other scored public configs
- Pathfinder `mizeroluckygall/pathfinder-gemma-4-agent-eda-baseline`: v1 "hard 4-minute self-limit,
  8-call analyzer, analyzer given only a summary" → **0.08**; v2 = romanrozen prompt/time policy, analyzer
  uncapped and given full issue, "Adaptive, not capped… `get_status()` every ~8 calls" → **0.12**.
  "Lesson from v1: a hard 4-minute self-limit finished comfortably but scored 0.08. Cutting hard tasks short
  cost more than it saved."
- Zhukov `zhukovoleksiy/gemma-4-walkthrough-first-submission` (D743365): starter kit + `max_time_minutes: 5`,
  thinking on → **0.00**; own coder+analyzer, **no eval_config**, thinking off → **0.10**; same with
  `max_time_minutes: 12`, `timeout_seconds: 300` → "Notebook Exceeded Allowed Compute" (>12 h). v3 now
  `max_time_minutes: 4, max_turns: 80, timeout_seconds: 120`, `max_output_tokens: 4096`,
  `skip_summarization: false`. His harness reading: "`include_thoughts: false` sends `enable_thinking: false`,
  so thinking is fully off"; "`thinking_budget` is never forwarded to vLLM"; "`EvalConfig` defaults are 60
  minutes, unlimited tool calls and 500 model calls per task"; "The Phase 2 verification pytest uses the same
  command timeout as `timeout_seconds`… the sample's 60 seconds could fail a correct patch".
- parthenos `nihilisticneuralnet/0-10-gemma-4-developer-agent-submission` → **0.10**: coder + `code_localizer`
  + `code_verifier` AgentTools (both T0.0, 2048 out, thinking_budget 768, include_thoughts false), coder
  prompt LOCALIZE/REPAIR/VERIFY with `rg -n -F 'literal' --glob '*.py' . | head -80`,
  `eval_config: timeout_seconds 60, max_tool_calls 40, max_time_minutes 4.5, max_turns 100`.
- `twangygarlic449/gemma-super-basic` → **0.08**: ONE agent, 5 tools (no write_file, no graph, no analyzer),
  T0.2/8192/thinking off, ~120-word prompt, no eval_config. Geremie Yeo's direct fork of romanrozen →
  0.08 in "14.5 hours" (D743140). nursrijan starter kit → 0.05. kozykappa "Triad" (localizer + reviewer,
  T0.18/0.08/0.05, eval 300 s/100/8 min/140 turns) → **0.03**.
- ISAKA (D744319) CV→LB: 0.18→0.05, 0.19→0.06, 0.23→0.12, 0.24→0.10 on the 129 public tasks: "Higher CV does
  not seem to translate into a higher LB". daoviet (rank 30): "~0.2 in local validation… LB dropped to <0.12".
- `leoprovorov/gemma-4-the-complete-guide-expanded` is only a byte-for-byte repack of `sample_submission`
  (no config value); `leoprovorov/gemma-4-agent-working-baseline` is a romanrozen fork.

## 3. Organizer statements (Ryan Holbrook = STAFF unless noted)
- Test set / order (D744258, D743506): "There are ~120 tasks in the test set, or about 60 in each of the
  public and private splits. They are scored during the same 12-hour run." Score truncation proves **58
  public tasks**; private "assumed equal". Repos: "curated from a set of private repositories" — hidden mix
  per repo is NOT disclosed; the 129 public tasks (fastapi/rich/requests/httpx) are a different instrument.
  D743817: "We did much more extensive reviewing and editing of the test tasks… We also checked that a
  failing test case for the frontier model's patch was something it could have gotten correct."
- Sequential + 12 h (D743063): "1. Sequentially. 2. The scorer reads those, and only those, four fields
  [timeout_seconds, max_tool_calls, max_time_minutes, max_turns]. The default is no limit. 3. Currently,
  hitting the 12-hour limit will error, but I'm planning on a fix that will score unfinished tasks as 0."
  D743964 (09-28): "12h overrun: Not yet. Budget per task using eval_config.yaml." "we don't support
  parallel calls." Validation excluded from the 12 h (D743663): "patch validation takes around two hours if
  a patch is submitted for every task… A 'no patch' submission only takes about ten minutes."
- Double-JSON-escaped tool results (D744272, whisperlast rank 40): "62 of 299 `edit_file` calls failed with
  `old_string not found`. For 39 of them (in 18 different tasks) the cause is provably the escaping."
  Ryan 09-29: "Thanks for the report. Addressing now." No deploy confirmed as of 09-30. D A M measured
  (30 contexts × 3 samples, T0.2): current double-JSON 22% edit failures, single-JSON 62%, raw text 0%.
- reasoning_content dropped between tool calls (D744354): Ryan 09-29: "a bug/incompatibility in how ADK
  and vLLM process reasoning tokens. vLLM fixed this in a later version. I'll add a patch accordingly and
  try to deploy later today. Unfortunately… we won't be able to rescore all existing submissions."
  → every thinking-ON score so far was taken with thoughts discarded each step.
- thinking_budget and seed are never sent to vLLM (D744566, D743365). Only `include_thoughts` and
  `max_output_tokens` reach the server. `thinking_level` is mapped to `reasoning_effort` and the organizer
  notebook strips it. Compaction: organizer notebook `token_threshold=14336`, README says 32768 (D743752,
  unanswered).
- LoRA: D743383 "only able to accept LoRA adapters"; D743964 "I applied a fix for LoRA loading yesterday
  [09-27]… total submission limit of 3GB". BUT D743508 (whisperlast): patched vLLM 0.19.1 registers each
  decoder layer twice and `reset_lora` wipes the weights: "any submission that ships an adapter… would score
  exactly like the base model." Ryan 09-26 "I will address"; Ayush Thakur 09-30 "Is there an update?" —
  none. D744331 (adithyagiri + whoami, 09-30): with any adapter, `--max-loras 8 --max-lora-rank 128` shrinks
  KV cache to **7,600 tokens**; ">14k-token prompt never returns"; "99% of episodes exceed 7,600 prompt
  tokens, so a submission that ships an adapter would time out on nearly every task". Unanswered.
  D743213: official `sample_submission` with adapters FAILED. **No adapter submission has ever scored.**
- Scoring bugs/resets: D743683 09-26 "requested more CPU, GPU or TPU" failures, rerun promised, then 09-28
  "I'm going to pause the rescore until we can resolve the queueing for the L4x4 machines." No LB reset.
  1 sub/day; scoring takes ~12 h; GPU quota is debited at 2× wall time for L4×4.
- Data: D742911 graphs contain 0 of 305 async functions ("still missing… no ETA"); D744040 embeddings
  near-collapsed (mean random-pair cosine 0.78–0.90; gold file in top-10 for 35/129 tasks vs 67 for plain
  grep on issue identifiers); D744577 one `search_similar_code` on FastAPI (`FastAPI`, `APIRouter`, `Body`)
  returns >100k chars → `ContextWindowExceededError` ends the task (6 of 246 calls).
- Distillation (D742807, Ashley Oldacre STAFF 09-29): allowed "as long as you are using those models in
  accordance with their model license terms". Self-generated gemma-4-31b trajectories fine (D743964).
- Skills (D744133, D743573): up to 1,000 skills × 50 MiB; "the ADK puts every skill's name and description
  into each model call". Custom Python tools only as skill scripts run via `run_command`. Callbacks registry
  is empty (Tarun Singhal, rank 19, unanswered): "the most common failure of gemma-4-31b is repeating the
  same tool call many times until the time budget runs out."
- Deadlines: entry/team merge 2026-11-25, final 2026-12-02 23:59 UTC; 2 final picks; private = other ~60
  tasks from the same 12 h run.

## 4. Per-task / repo solve-rate posts
- No organizer per-task data. Hidden repos are private and undisclosed.
- Public-set anatomy (D743957, osama133): "57% of the public tasks are single-file fixes of 20 lines or
  fewer; in ~76% the issue names neither the file nor the function to change; about 1 in 6 fixes touch
  async code; issue length does not predict fix size."
- Local gold-patch validity (D743973/D744370/D742882): in the public Docker sandbox 54/67 fastapi tasks fail
  regardless of patch (starlette 1.6.0 forced, `typing_inspection`/`inline_snapshot`/`dirty_equals`
  missing); 8 requests tasks unfixable on py3.13 (`VERIFY_X509_STRICT`), rich_3472 dead; rich_3468 passes
  with an empty patch. In the Kaggle subprocess image 71 gold patches pass (42 rich, 29 fastapi). Ryan:
  "I can confirm that the hidden tasks validate at 100% with a 'gold patch' submission." → local CV must be
  restricted to gold-passing tasks; rich is the only clean public repo.
- `dariushafshar/gemma-4-lb-58-tasks-bronze-is-a-124-team-tie`: within a tie rank = submission time; two
  agents one task apart keep public order on private only ~60% of the time; "spend the second [final pick]
  on a *different* agent rather than a near-copy of your best: a near-copy tied with your best adds 0.80
  expected private tasks, an unrelated agent two tasks lower on public adds 1.02."

## 5. Five tactics the top entries use that we do not (ranked)

Our current bundle: T1.0/top_k 64, `eval_config` 4 min · 35 calls · 45 turns, all 9 tools on the coder,
1,672-word coder prompt, `skills/python-bugfix` (5 reference files + script), analyzer at T1.0 capped to
8 calls, `skip_summarization: false`. Public score 0.06 = 4 tasks; the 0.12 wall is 7 tasks.

1. **Drop `eval_config.yaml` (or raise it to >= 8 min / 100 calls) and let `get_status` self-pace.** Every
   public score >= 0.12 shipped no eval_config (scorer defaults: 60 min, 100 calls, 300 s). Hard 4–5 min caps
   scored 0.08 (Pathfinder v1, Black Cat v5), 0.00 (Zhukov v1). Risk: >12 h overrun still errors; the
   0.12 bundle finishes because thinking is off and the prompt makes the model quit early on its own.
2. **Temperature 0.2 / top_k 40, thinking off, 8192 output tokens.** Black Cat's T1.0 variant scored 0.06
   (= us); all 0.10–0.15 public bundles use T0.2. With `reasoning_content` dropped every step, thinking-on
   is pure cost until the vLLM patch lands (and thinking_budget is never sent anyway).
3. **A short, generic ~450-word coder prompt, no skills.** Our 1,672-word prompt + a skill (whose name and
   description ride in every call) is exactly the "long lab-derived rules" pattern that took Black Cat from
   0.10 to 0.05. The 0.15 bundle has no skills and no repo-specific reference files.
4. **Keep graph tools off the coder; give the analyzer the full issue, same sampling, uncapped,
   `skip_summarization: true`, fixed 6-field report.** We cap the analyzer at 8 calls and hand it a one-line
   request (Black Cat/Pathfinder v1 did the same: 0.10/0.08). Also tell the analyzer to query specific
   symbol names and never broad class names (D744577 context blow-up).
5. **Escape-safe editing rules and fixed-format verification.** Because tool results are double-JSON-escaped,
   the top prompt says "Copy `old_string` verbatim… strip any line-number prefixes… If an edit fails twice,
   re-read the exact lines and retry with a smaller unique snippet", plus mandatory `py_compile` + repro +
   nearest `pytest -x -q -k`. Until the harness fix ships, add: prefer `sed -n` output for lines containing
   `"""`/backslashes, keep `old_string` to 1–3 lines without quotes where possible, fall back to a Python
   `str.replace` via `run_command` after two failures.

Not worth doing now: LoRA (adapters are silently zeroed and shrink KV to 7.6k tokens; no adapter has ever
scored), local CV on fastapi/requests (gold patches fail in the public sandbox), and chasing 0.13 vs 0.15
differences (two tasks, within run-to-run noise of a byte-identical zip).
