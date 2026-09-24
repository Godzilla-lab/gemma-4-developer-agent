# Research synthesis and plan (updated after full-paper and harness reads)

## Sources (all read in full unless noted)
- `05_official_harness.md`: the organizers' swegemma / adk_submission / adk_eval_core source, with file:line citations. The key claims were re-checked by hand.
- `papers/swe_agent_and_swe_bench.md`: SWE-agent (118 pp) and SWE-bench (52 pp).
- `papers/scaffolds_and_graphs.md`: Agentless, AutoCodeRover, OpenHands, RepoGraph, CodexGraph.
- `papers/open_swe_models.md`: Skywork-SWE, SWE-Fixer, Lingma SWE-GPT.
- `papers/training.md`: SWE-Gym, SWE-smith, R2E-Gym, SWE-RL.
- `04_locagent_paper.md`: LocAgent.
- `01`–`03`: early web and snippet surveys, superseded where they conflict with the above.

## What decides the score (ranked)
1. **Not crashing.** A context overflow is an unhandled error and scores 0 even after `submit_patch`. Running out of turns is caught and the diff is kept. Keep history under ~24k tokens and cap the turns (v3 does both).
2. **Correct and complete fixes.** 52% of SWE-agent failures are wrong or over-specific fixes, and only ~15% are localization. The grade requires every existing test in the target files to pass (median 51 of them). So:
   - reuse existing helpers
   - update siblings
   - run the module's existing test file before submitting (+2.6 in SWE-Fixer, +4.5 inside R2E-Gym's hybrid verifier)
3. **Localization on no-hint tasks (59%).** Keyword-to-entity search is the most valuable tool (LocAgent ablation: −19 without it). File skeletons beat full files (Agentless). Fixed search commands beat query languages for weaker models (CodexGraph). Use the graph for one hop, at edit time only (RepoGraph).
4. **Edit hygiene.** Syntax-check every edit (+3.0, SWE-agent). After one failed edit, the success chance drops from 90.5% to 57.2%, so never resend it.
5. **Training (later, modest).** Expect +0 to +5 points on a strong base. Train on successful runs only, capped at 2–3 per task, in the exact tool format, from repos that are not in the dev set. Use LoRA r 32–64 on all linear layers. Evaluate with 3 seeds (±4 points of noise at n=129). Teacher-free evidence is thin; the SWE-RL hint-then-drop recipe is the best teacher-free idea.

## Versions
| Version | Status | Contents |
| --- | --- | --- |
| v2 anchor | ready | Proven settings plus the research prompt |
| v3 anchor | ready (compiled with the official compiler) | + eval_config turn and tool caps, harness- and paper-backed rules (tail, summarized grep, outline first, reuse helpers, no repeated failed edits, run existing tests, ~20-call target) |
| v4 (next) | planned | `code_search.py` skill script (AutoCodeRover commands plus skeleton, fuzzy names, covers async), analyzer sub-agent A/B, thinking on/off A/B |
| Later | planned | Local eval on Kaggle (organizer notebook promised), then self-generated trajectories and LoRA |
