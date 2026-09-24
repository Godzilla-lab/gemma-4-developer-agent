# Research synthesis and plan

Built from the four notes in this folder:
- 01: agent scaffolds
- 02: training open models
- 03: context, graphs, Gemma and ADK
- 04: the LocAgent paper, read in full

Sources are tagged in each note. arXiv, Hugging Face and OpenReview were blocked, so many numbers in 01–03 are **search snippets**. 04 comes from the full PDF.

## The big picture
1. **Gemma 4 31B can do this task.** One snippet reports 53.9% on SWE-bench Verified (vals.ai, probably with 128k context and a generous budget). The public leaderboard top is 0.12. The gap is our **constraints**:
   - 32k context
   - about 6 minutes per task (12 h for ~120 tasks)
   - INT4 serving
   - PR-title prompts on private repos
   
   So **scaffold engineering comes first**, then LoRA that teaches the model *our* scaffold.
2. **Localization is the main failure,** and **keyword-to-entity search matters most** there. In LocAgent's ablation, removing it costs −19 points of file accuracy, while graph traversal adds +2. The provided graph tools are weaker than LocAgent's:
   - `calls` edges only
   - no async functions
   - half the graph and embedding files are empty (forum audit #742911)
   - `search_similar_code` needs an exact symbol name
3. **The context window is the silent killer.**
   - ADK auto-compaction effectively never fires in this harness (see 03 §A), and vLLM rejects any request where prompt + max_tokens > 32,768.
   - With max_output_tokens=8192 we have about 24k of history, roughly 8–10 file reads.
   - Sub-agents are the only real context isolation.
4. **Late-stage failures are common.** 60–69% of failed runs by strong models had already edited the right functions, and some reached the gold patch and then damaged it (snippet). Stop and submit as soon as the fix is verified.
5. **Training:**
   - Rejection-sampling SFT on the model's own successful runs needs no teacher, and a few hundred trajectories give real gains (SWE-Gym: +14 points from 491 runs; LocAgent: about 800 runs).
   - **Risk to check first:** an open vLLM issue reports poor output for high-rank all-layer LoRA on W4A16 bases.
   - Full RL is out of budget.

## Roadmap (ordered by expected value per effort)

| # | Change | Evidence | Status |
| --- | --- | --- | --- |
| 1 | 8k output reserve, grep-first, `py_compile` after edits | #1 notebook, SWE-agent ACI ablation (linting 18.0 vs 10.3) | **done (v1)** |
| 2 | Context-budget rules in the prompt: narrow reads, `head`, no re-reads, `get_status` every ~8 calls | 03 §A | **done (v2)** |
| 3 | "Checkpoint and stop": submit once the fix is verified, no extra refactors | 01 (coherence collapse) | **done (v2)** |
| 4 | Graph-tool caveats: no `edge_type`, may be empty, missing async, fall back to grep | 03 §B, forum #742911 | **done (v2)** |
| 5 | LocAgent 4-step analyzer with ranked `path:Qualified.name` output; task text at the end of the prompt for prefix caching | 04, 03 §C | **done (v2)** |
| 6 | `find_entities.py` skill script (AST index + name/BM25 search, fold/preview/full output) | 04 ablation, Aider repo map (03) | blocked: need `run_skill_script` signature from `sample_submission` |
| 7 | Temperature A/B: 0.3 vs 1.0 (Gemma default, LocAgent) | 03 §C, 04 | needs a submission slot or local eval |
| 8 | Reviewer step before submit (diff vs PR text checklist) | 01 (SWE-Search, Agentless) | after 6; costs calls |
| 9 | Local eval harness on the 129 dev tasks | all notes | needs GPU |
| 10 | Dummy LoRA on the exact W4A16 stack, then rejection-sampling SFT | 02 | needs GPU; check the forum distillation ruling |

## Submission plan (1 per day)
- **Day 1:** `anchor.zip` (v1, tag `v1-anchor`).
- **Day 2:** `submission.zip` or the v2 anchor (context and finishing rules plus the LocAgent analyzer).
- **Day 3+:** one variable per submission (temperature, then the skill script, then the reviewer). Keep an experiment log in `docs/experiments.md`.

## Open questions (test when we have a GPU; details in 03 §4)
- Does compaction ever fire? What happens at context overflow?
- Is `thinking_budget` enforced at all? (Upstream LiteLlm may not forward `thinking_config`.)
- Does `skip_summarization: true` cause extra nudges? Compare with `false`.
- Do the graph tools help at all? Compare four setups: none, graph only, grep plus repo map, and all.
