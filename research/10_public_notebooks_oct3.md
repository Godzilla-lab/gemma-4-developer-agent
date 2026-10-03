# 10 · Public notebooks after the Sep 30 scorer update (2026-10-03, ~12:30 UTC)

Method: `kernels/list?competition=gemma-4-developer-agent` (dateRun, voteCount, scoreDescending, page 2) gives
the full public set (~101 notebooks). Sources pulled with `kernels/pull`. Scores come from
`POST /api/i/kernels.LegacyKernelsService/GetKernelViewModel {"authorUserName","kernelSlug"}`, which returns
`kernel.bestPublicScore`, `bestSubmissionScore{scoreFormatted, kernelVersionNumber}` and the linked
`submission{id, scoreFormatted}`. This is the only per-notebook score source; `get_notebook_info` (MCP) and the v1
REST API do not expose scores. Submission ids above ~56715000 were scored by the updated (v28) scorer.

## 1. Answer: no public notebook scores above 0.12

- The **highest `bestPublicScore` of any public notebook is 0.12**: four notebooks (Black Cat v10, Gemma 4 SuperAgent v3,
  romanrozen v1, Pathfinder v1), and all four ship the romanrozen bundle or a near-copy. Every 0.12 was scored
  **before** the update.
- `kozykappa/top-2-gemma-eda-lb-score-0-15`, the "0.15 copy", now returns **404** (deleted or made private).
- No notebook title or body claims a score of 0.13 or higher for its own bundle. Text searches for "0.15/0.17" only
  match mentions of other teams. dmitriigluzdov (10-03) wrote: "Public LB snapshot checked October 3 shows a leader at
  **0.24** and three teams at **0.17**. The discussions and public notebooks reviewed … do not establish the method
  behind those scores."
- Live LB top 20 (10-03): 0.24 ТониСтарк собрал реактор в яме (10-03 00:41); 0.17 Lasme, Anh Nguyen Duong,
  Reiji Kobayashi, Kirill Labzin; 15 teams at 0.15. None of them has public code.
- **Inference: the 0.17 / 0.24 teams are not running a public notebook bundle.** The public romanrozen bundle
  scores 0.08 to 0.10 post-update (table below), so a public ~0.17 notebook is ruled out.

## 2. Post-update evidence on the romanrozen/kozykappa bundle (it got worse, not better)

| Notebook (version) | Bundle | Sub id | Post-update score |
|---|---|---|---|
| heliosli/gemma-4-dual-agent-reproducible-baseline v1 (10-01 23:41) | **byte-identical** romanrozen zip (asserts sha `f3534769…`) | 56761834 | **0.08** |
| matterhorn3838/gemma-gemini-the-ultimate-duo v1 (10-01 22:43) | `profile="top_bundle"` = romanrozen verbatim | 56761816 | **0.08** |
| us (top bundle unmodified) | romanrozen | — | **0.10** |
| kevlarzanderchi/gemma4-prompt-improvement-agent v2 | romanrozen + 32-line AST helper in /tmp + "Environment facts" (system.md 801 words) | 56762143 | 0.08 |
| jek1wantaufik/gemma-4-developer-agent-lean v1 | romanrozen 5-file layout, loaded from a private model dataset (`jek1wantaufik/buddy`) | 56763681 | 0.08 |

Pre-update, the same zip scored 0.12 (romanrozen, Pathfinder, Black Cat v10) and 0.15 (kozykappa). Post-update it
scores 0.08, 0.08 and 0.10. Either run-to-run noise is about ±2 tasks or the update (single-JSON tool output: D744272
measured edit_file failures rising 22% → 62%) hurt this bundle.

## 3. Bundles of the notebooks you asked about

All use model `gemma-4-31b-it-qat-w4a16-ct`, top_p 0.95. "RR" = romanrozen coder prompt (~450 words) + analyzer prompt
(LOCATION/ROOT CAUSE/FIX PLAN/RELATED/TESTS/CONFIDENCE, ≤250 words).

- **flexonafft/gemma-4-budget-aware-coding-agent**: best **0.08** (v2 "adaptate pathfinder-derived", pre-update).
  v6 submitted 10-03 09:41 (sub 56794984), not scored yet. v6 = RR prompts verbatim, coder `pathfinder_adapted` gets
  **graph tools too** (run_command, read_file, edit_file, write_file, get_status, submit_patch, search_similar_code,
  get_code_neighbors, get_code_subgraph) + agent_tool code_analyzer (skip_summarization true; analyzer
  run_command/read_file/3 graph tools). Sampling T0.2, top_k 40, max_out 8192, thinking_budget 4096,
  include_thoughts false. **eval_config: timeout_seconds 180, max_tool_calls 40, max_time_minutes 4.5, max_turns 80.**
- **dmitriigluzdov/gemma-4-measure-before-you-tune**: no notebook score yet (v7 10-03 04:12, sub 56789168 pending).
  Ships the RR bundle byte for byte (content sha `1ef16e9c…`), no eval_config. Its own evidence-first prompt variant
  scored 0.08 (sub 56700442, pre-update). Other findings: trained LoRA = NO-GO (2/32 vs 4/32 base on local mini-eval);
  118/280 local rollouts errored (81 five-minute timeouts, 32 snapshot-extraction failures).
- **liuuu114514/gemma4-agent-0-12points**: no linked submission and no score (the "0.12" in the title is the RR
  baseline, not this bundle). analyzer+coder; coder `configs/sampling_coder.yaml` **T0.05, top_k 20, thinking_budget
  2048**, analyzer T0.2/top_k 40/4096, max_out 8192, include_thoughts false on both; coder has 6 base tools, analyzer
  5 read-only; no eval_config; analyzer description "MUST be called first with the full issue text".
- **heliosli/gemma-4-dual-agent-reproducible-baseline**: **0.08** post-update (see §2). Exact RR zip, no eval_config.
- **jek1wantaufik/gemma-4-developer-agent-lean**: **0.08** post-update. RR file layout; contents come from a private
  dataset, so the sampling values are not visible in the source.
- **alfira17/the-gemma-4-developer-agent-competition**: v7 submitted 10-03 10:46 (sub 56796059), not scored. Single
  agent `gemma_repo_engineer`, 9 tools (6 base + 3 graph), no sub-agent. **T0.15**, no top_k, max_out 8192, budget 3072,
  include_thoughts false. eval_config **60 s / 40 calls / 4.5 min / 100 turns**. Prompt 266 words, five steps
  LOCALIZE / REPRODUCE / REPAIR / VERIFY / SUBMIT, "reserve time to edit, verify, and submit".
- **shorooghahmadi/patchpilot-gemma-4**: v3 submitted 10-01 (sub 56749819); **still no score 2 days later**, so it
  probably errored or ran past 12 h. This is the only recent public bundle with **thinking ON**: `include_thoughts:
  true, thinking_budget 2048`, T0.2, no top_k, max_out 8192 (coder and analyzer). eval_config **300 s / 60 calls /
  30 min / 120 turns** (30 min × ~120 tasks cannot fit in 12 h). Coder prompt (~230 words) and analyzer use a
  `{problem_description}` placeholder. It ships a `skills/repo_navigation/SKILL.md` that agent.yaml never references.
- **matterhorn3838/gemma-gemini-the-ultimate-duo**: **0.08** post-update (top_bundle profile = RR verbatim).
  SuperAgent: best **0.12** at v3 (pre-update). v4 (sub 56744439) has no score; a forum post reports the 10-03 SuperAgent
  sub 56785158 as `SubmissionStatus.ERROR`. It embeds two other archives: the "anchor" (0.10 twice, T0.2,
  max_out 4096, analyzer T0.1/2048) and the "compact" (0.08, T0.15, budget 2048, eval 60 s/24/4 min/40).
- **lucifer19/black-cat-swe-agent-pack-instinct** (v12, 10-02): best **0.12 = v10**, the RR zip byte for byte
  (sha `f3534769…`, scored about 09-30). Its linked sub 56668713 = 0.10. v11 (adds a `repo-scout` skill) and
  v12 "State Card" (changes coder/analyzer prompts + per-task time limit in eval_config) have **no LB score**.
- liujiahua2358/gemma-4-walkthrough-first-submission (10-03, sub 56794559 pending) is a copy of zhukovoleksiy's
  walkthrough. zhukov best **0.10** (v3, no eval_config). The later version uses eval_config 120 s / 4 min / 80 turns,
  because the 12-min/task version failed with "Notebook Exceeded Allowed Compute".

## 4. Thinking ON after the update

- **No public claim that thinking ON helps.** Every public bundle that scored keeps `include_thoughts: false`. The one
  thinking-ON bundle (PatchPilot) has no score.
- D745059 (kingychiu, 10-02; +1 comment 10-03): in adk_submission 0.2.12, `include_thoughts:false` →
  `enable_thinking:false`, so no reasoning is generated. The only choices are "no reasoning" or "reasoning generated
  **and retained** across tool calls". There is no hidden-thinking mode, and the request has no staff reply.
- Earlier notes (09 §1) apply: with persistence fixed, thinking-ON context grows faster and hits compaction and the
  32k limit earlier (marcinstecki).

## 5. Infra noise to account for
- 10-03: two notebook submissions that ran COMPLETE ended in `SubmissionStatus.ERROR` "system error" (D744807 reply).
  10-01: a GPU outage. The queue is long (D745625: GPU notebook queued 3+ h).
- D743063 (10-03): two subs crossed 12 h and still scored (56667603, 56701670); one later crossing errored.

## 6. Bottom line
No public notebook ≥ 0.13 exists, so there is nothing to put under `submission_candidates/`. The best public bundle
is still the RR one, which scores 0.08 to 0.10 post-update. Pending results worth re-checking via GetKernelViewModel
in ~12 h: flexonafft v6 (RR + coder graph tools + 4.5-min eval_config), alfira17 v7 (single agent T0.15) and
dmitriigluzdov v7 (one more post-update sample of RR).
