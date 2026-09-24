# 01 — Agent scaffolds, workflows and prompting for SWE-bench-style issue resolution

Scope: what is known to work for issue resolution, filtered for our constraints (Gemma 4 31B INT4, 32k context,
declarative ADK only, ~6 min wall-clock per task on average: 12 h / ~120 tasks).
Evidence tags: **(README/blog)** = read from a project README/config/blog. **(search snippet)** = only seen in a
search-engine snippet of a paper, so treat numbers as approximate. arxiv/openreview/HF/aider.chat/swebench.com were
blocked, so paper numbers come from snippets.

**Budget reality check.** 6 min per task on 4x L4 serving a 31B INT4 model allows roughly 15-30 LLM turns, not the
100-250 steps SWE-agent and mini-swe-agent assume (mini-swe-agent's SWE-bench config uses step limit 250,
README/blog). So sampling many patches and voting (Agentless, SWE-Search MCTS, Aider's 6 attempts) mostly does not fit. The
approaches below that transfer are the ones that make **one trajectory** more accurate: structured localization,
a good ACI, and a verify-then-stop discipline.

---

## 1. Most actionable for us (10 changes)

1. **Split localization into its own read-only sub-agent that returns a compact JSON verdict.** Use a
   `SequentialAgent[Localizer -> Fixer -> Reviewer]`. The Localizer (an `agent_tool` or first sub-agent with `output_key`)
   gets only search/graph/read tools and must return `{files:[...ranked], symbols:[file::Class.method], edit_sites:[...], reasoning}`,
   capped at about 300 tokens. The Fixer starts with a clean 32k window that holds this verdict instead of the whole
   exploration history. Evidence: Agentless's hierarchical localize→repair split is competitive with full agents
   (Lite 27.3% originally, 40.7% and Verified 50.8% with Claude 3.5 Sonnet, $0.34/issue, README/blog). SWE-Fixer
   (open 72B, separate retrieval and editing modules) gets 32.8% on Verified (search snippet). Localization is our #1 gap
   (TF-IDF Hit@1 34%).
2. **Make localization hierarchical and multi-signal, Agentless-style.** Prompt the Localizer to go in this order:
   (a) extract identifiers, error strings, CLI flags and config keys from the PR text; (b) `git grep -n` those plus
   `search_similar_code` on every extracted symbol name; (c) look at the repo tree (`git ls-files | head` or filtered by
   directory) and pick the top 3-5 files; (d) for each file look at the **skeleton only**
   (`grep -nE '^\s*(class|def) '`), not the full body; (e) only then read ~100-line windows around 1-3 candidate
   functions. Agentless merges LLM-picked files with embedding-retrieved files (search snippet). LocAgent's graph
   search/traverse/retrieve tools reach file-level Acc@5 of up to 94% on Lite (search snippet). Add a skill `localize/SKILL.md`
   that holds this recipe and a `skeleton.sh` script.
3. **Use the code-graph tools for multi-hop expansion, not for the first search.** Once there is a candidate symbol,
   call `get_code_neighbors`/`get_code_subgraph` to find callers, callees, subclasses and sibling implementations. This
   is where multi-hunk and second-file edits hide (55% of our fixes are multi-hunk). RepoGraph ego-graphs around
   relevant symbols added a mean ~32.8% relative improvement across frameworks (+2.34 abs on Agentless, 29.67% Lite,
   search snippet). CodexGraph (graph DB queries) reached 22.96% on Lite, on par with AutoCodeRover (search snippet).
   Because `search_similar_code` needs a symbol key, the prompt must say "only call it with an exact symbol name you
   have already seen in grep or skeleton output".
4. **Use AutoCodeRover-style structural search commands and summarized search output.** Give recipes such as
   "find class X: `git grep -n 'class X\b'`", "find method m in class X", or "search code in file". Always use
   summarized, capped output: `git grep -c` first, then `-n | head -30`. SWE-agent ablation: summarized search 18.0% vs
   iterative one-result search 12.0% vs no special search 15.7% (search snippet). AutoCodeRover's AST search APIs
   (search_class, search_method_in_class, search_code_in_file, and others) with stratified retrieval got 19% on Lite
   originally and 37.3% Lite / 46.2% Verified later (README/blog, repo title).
5. **Windowed reading only: never `cat` a whole file.** SWE-agent found a 100-line window (18.0%) beat 30 lines
   (14.3%) and whole-file display (12.7%) (search snippet). Our `read_file` (150 lines) already fits. The prompt should
   ban `cat file.py` and whole-file `write_file` on existing files, and tell the model to read with offsets around grep hits.
6. **Validate syntax after every edit.** SWE-agent's lint-guarded edit was worth a lot: removing its editor dropped
   Lite from 18.0% to 10.3% (search snippet). Aider lints after every edit and got files right in 70.3% of Lite tasks
   (README/blog). Because the ACI cannot be changed, put it in the prompt and a skill script:
   after each `edit_file`, run `python -m py_compile <file> && python -m pyflakes <file> 2>/dev/null | head`, and if it
   fails, fix or revert the edit before doing anything else.
7. **Keep search/replace (`edit_file`) as the only edit format, with small unique anchors.** Aider: flexible matching
   of edits matters. Disabling flexible patching gave 9x more edit errors. Unified diffs cut GPT-4-Turbo "lazy"
   elisions 3x (20%→61%) versus its search/replace at the time (README/blog). Diff-XYZ found search/replace best for larger
   models (search snippet). Rules for the prompt: `old_string` should be 3-10 lines copied verbatim from the latest
   `read_file` output, re-read after each edit, never use `...` placeholders, one logical hunk per call.
8. **Use a time-boxed reproduction step, and optional regression runs.** The SWE-agent default and mini-swe-agent
   workflows are the same 5 steps: find code → write a reproduce script → edit → rerun → edge cases (README/blog). Agentless
   and Kimi-Dev (BugFixer+TestWriter, 60.4% Verified with an open 72B, search snippet) validate with reproduction tests.
   TestPrune reports +8-13% relative from reusing existing regression tests (search snippet). For us: allow at most 2
   commands to build `/tmp/repro.py` (outside the repo). If the PR text is too vague to reproduce (e.g. "fix fonts"),
   skip reproduction and run the nearest existing test file with `pytest -x -q path::test` instead.
9. **Checkpoint the patch and stop once it verifies, which prevents "coherence collapse".** A 16.7k-trajectory study
   found that 60-69% of failures of capable models edited the *correct* functions and still failed. In 5 cases the
   agent had produced a patch identical to the gold patch and then destroyed it. An edit-commit checkpoint recovered all 5
   (search snippet). The prompt should say: "As soon as repro/tests pass and the diff is minimal, run
   `git diff > /tmp/best.diff` and call `submit_patch`. Do not refactor further." Failed trajectories are also
   12-82% longer than successful ones (search snippet), so length itself is a signal to wrap up.
10. **Add a read-only Reviewer sub-agent plus a pre-submit checklist.** SWE-agent's `review_on_submit_m` forces
    a look at the diff, removal of the repro scripts, reverting touched test files, and a re-submit (README/blog). SWE-Search's
    value/discriminator agents gave a 23% relative gain across 5 models including Qwen2.5-72B and Llama-3.1-70B
    (search snippet). Our Reviewer gets the PR text plus the `git diff` and answers in about 150 tokens: (a) does the diff
    address every sentence of the PR? (b) are there other call sites or sibling code paths that need the same change
    (grep the changed symbol)? (c) did anything stray get in (debug prints, test edits, new files)? Use a
    `LoopAgent(max_iterations=2)` over [Fixer, Reviewer] with an exit when the Reviewer says OK. This fits the time budget and
    directly targets incomplete multi-hunk fixes.

Also consider these (lower confidence): the strongest open-model numbers all come from **fine-tuned** 24-32B models
(SWE-agent-LM-32B 40.2%, OpenHands LM 32B 37.2%, Devstral Small 46.8% Verified; README/blog + search snippet). A
LoRA trained on localization/edit trajectories is probably worth more than any prompt change, and LocAgent's fine-tuned
Qwen-32B reached 92.7% file-level accuracy (README/blog).

---

## 2. Per-approach notes

### SWE-agent (Princeton/Stanford)
- **What:** a ReAct agent with a custom Agent-Computer Interface (ACI) defined in one YAML. Current default: tool bundles
  `registry`, `edit_anthropic` (str_replace editor), `review_on_submit_m`. The instance template gives a 5-step workflow
  (find/read → reproduce → edit → rerun → edge cases) (README/blog, `config/default.yaml`).
- **Ablations (Lite, GPT-4, search snippet):** full ACI 18.0%. No edit+lint 10.3%. Whole-file view 12.7%, 30-line
  view 14.3%, 100-line view 18.0%. Iterative search 12.0%, no search tool 15.7%. **Full history 15.0% vs last-5
  observations 18.0%.**
- **Transfers:** the design principles (small windows, capped summarized output, lint-on-edit, compressed old
  observations, submit review) all become prompt/skill rules. The history finding supports ADK's 15-event compaction.
  Tell the model to write key facts (candidate file, line numbers, repro command) to a scratch note
  (`/tmp/notes.md`) so they survive compaction.
- **Doesn't transfer:** custom tool implementations (we cannot change the ACI), 100+ step budgets.

### mini-swe-agent
- **What:** about 100 lines of agent code. Bash is the only tool, the history is linear, and each command runs in a fresh
  subprocess. It scores >74% on Verified with frontier models (README/blog). SWE-bench config: 5-step workflow, "do not modify tests or
  config files", separate "create patch" and "verify patch" commands before the submit sentinel, step limit 250
  (README/blog, `benchmarks/swebench.yaml` v2.2.1). It is the harness behind the swebench.com "bash-only" board.
- **Open-model data points (search snippet):** Qwen3-Coder-30B-A3B 33.2%, gpt-oss-120b 26.0% on Verified bash-only.
  Gemma 3 27B scored 11.38% on SWE-Bench **Pro** with mini-swe-agent. That is a harder set, but it is a useful floor for our model family.
- **Transfers:** a simple scaffold with a strong model is competitive, so it is safer to spend effort on prompt
  clarity and localization than on elaborate agent trees. Adopt its rule "each command is a fresh subshell,
  prefix with `cd /workspace &&`" and its explicit "don't modify tests/config".

### Agentless (UIUC)
- **What:** a fixed pipeline. (1) Hierarchical localization: repo tree → top-N files (LLM, merged with embedding
  retrieval) → **skeleton** of each file (class/def signatures + class fields + module comments) → relevant
  elements → exact edit lines. (2) Repair: sample several search/replace diffs. (3) Validation: regression-test
  selection plus generated reproduction tests, then rerank (README/blog, search snippet).
- **Numbers:** Lite 27.3% (GPT-4o), 40.7% (Claude 3.5 Sonnet), Verified 50.8%, $0.34/issue (README/blog).
- **Transfers:** the *skeleton* trick is the key context saver for 32k and can be a skill script. The file→element→line
  funnel works as a Localizer prompt. Merging LLM guesses with retrieval (our `search_similar_code` + grep) applies directly.
- **Doesn't transfer:** many samples plus test-based reranking needs orchestration code and much more time than
  ~6 min/task. A `ParallelAgent` with 2 Fixers could imitate it, but without a selector tool it would only double cost.

### AutoCodeRover (NUS)
- **What:** stratified context retrieval using AST-backed search APIs (`search_class`, `search_method`,
  `search_method_in_class`, `search_method_in_file`, `search_code`, `search_code_in_file`). The LLM issues several calls
  per stratum, then commits to buggy locations. Optional spectrum-based fault localization (SBFL) ranks methods by test coverage when a failing test exists (search snippet).
- **Numbers:** 19% Lite originally. Later versions report 37.3% Lite, 46.2% Verified pass@1, <$0.7/task (README/blog repo title).
- **Transfers:** "batch several searches per turn" works well with slow decoding (one turn, several `git grep` joined
  by `;`). Our graph tools are close to its APIs. SBFL only works if a failing test exists, which we rarely have. An approximate
  version: run the relevant test module and collect traceback frames.

### OpenHands / CodeAct
- **What:** a general agent whose actions are bash/python code plus an editor. It has an optional LLM-summarizing context
  condenser.
- **Numbers:** condenser on Verified: 200 vs 203 resolved (no loss) with bounded per-turn cost (README/blog).
  OpenHands LM 32B (a Qwen2.5-Coder-32B fine-tune, SWE-Gym RL) got 37.2% Verified. Devstral Small 24B got 46.8% Verified in
  OpenHands (README/blog, search snippet).
- **Transfers:** summarizing old events costs essentially nothing, which supports relying on ADK compaction. The best 24-32B open results
  come from models trained *for the scaffold*, so a LoRA on our exact tool schema could help.

### Moatless Tools / SWE-Search
- **What:** "good tools that insert the right context" instead of free-form agency: code search, context management,
  and optional MCTS tree search (README/blog).
- **Numbers (Verified mini, README/blog):** Qwen2.5-Coder-32B (ReAct flow) 32%, Llama-3.1-405B 28%, DeepSeek-V3 36%,
  DeepSeek-R1 50%, Claude 3.5 Sonnet 46%, gpt-4o-mini 16%. The README recommends the ReAct text format for open models
  without native function calling. SWE-Search MCTS gave +23% relative across 5 models (search snippet).
- **Transfers:** a well-chosen context set plus a mid-size open model is enough to reach roughly 30%. Tool-calling
  reliability matters. One study reports a 42% tool-error rate for Qwen3-32B (search snippet), so give each agent few tools with
  clear names and examples in the prompt, and validate that vLLM's Gemma tool parser round-trips reliably.
- **Doesn't transfer:** MCTS needs orchestration and time.

### Aider
- **What:** a non-agentic pair programmer. The **repo map** uses tree-sitter to extract definitions and signatures and ranks files
  with a graph algorithm over file dependency edges, within a token budget (default 1k tokens, larger when no
  files are in chat) (README/blog). Edit formats: whole, diff (search/replace), diff-fenced (for Gemini), udiff (for GPT-4
  Turbo laziness), editor-* for architect mode (README/blog).
- **Numbers:** 26.3% Lite with 6 attempts alternating GPT-4o/Opus (GPT-4o alone 20.3%). Files were right in 70.3% of tasks
  (README/blog). Udiff: 20%→61% on the laziness benchmark. Disabling flexible patching gave 9x more edit errors (README/blog).
- **Transfers:** a skill script that prints a ~1k-token repo map (top-ranked files plus signatures) would be a cheap
  localization aid. The "architect/editor" split corresponds to a Localizer/planner sub-agent plus a Fixer. Our `edit_file`
  already has flexible matching, which Aider shows is essential.

### Graph-based localization: LocAgent, RepoGraph, CodexGraph, CodeRAG
- **LocAgent:** heterogeneous graph (files/classes/functions; import/invoke/inherit edges) with tools
  SearchEntity / TraverseGraph / RetrieveEntity. File Acc@5 up to 94.16%, function Acc@10 77.37% on Lite. A fine-tuned
  Qwen2.5-Coder-32B reached 92.7% file-level accuracy and +12% Pass@10 downstream (README/blog, search snippet). **Most
  directly relevant**: our graph tools map almost 1:1 to its three tools, so copy its tool-use pattern (search entity →
  traverse 1-2 hops → retrieve body) into the Localizer prompt.
- **RepoGraph:** line-level definition/reference graph that retrieves ego-graphs around relevant symbols. Plug-in gain of
  +2.34 abs on Agentless (29.67% Lite), about 32.8% mean relative gain across frameworks (search snippet).
- **CodexGraph:** Neo4j plus LLM-written Cypher, 22.96% Lite (search snippet). A second agent was needed to get query
  syntax right, which argues for simple fixed-signature graph tools for a 31B model.
- **CodeRAG:** requirement graph mapped to a code dependency/semantic graph. Large Pass@1 gains on DevEval code *generation*
  (search snippet). This is less relevant to issue fixing.

### Open-model trained pipelines: SWE-Fixer, Kimi-Dev, SWE-smith
- SWE-Fixer: BM25 plus a light LLM for coarse→fine file retrieval, then an editor LLM. 24.7% Lite / 32.8% Verified (search
  snippet). Kimi-Dev-72B: agentless training (BugFixer + TestWriter), 60.4% Verified (search snippet). SWE-agent-LM-32B:
  Qwen2.5-Coder fine-tuned on 5k SWE-smith trajectories, 40.2% Verified (search snippet). **Lesson:** a two-stage
  retrieve-then-edit design works for open models, and trajectory fine-tuning gives the large jumps.

---

## 3. Failure modes and mitigations

| Failure mode | Evidence | Mitigation in our declarative setup |
|---|---|---|
| Wrong file / never viewed gold file | Taxonomies list "file localization failure" first. Smaller Qwen (8B/32B) have more search failures than larger models (search snippet). Our TF-IDF Hit@1 is 34% | Localizer sub-agent with hierarchical funnel (identifiers → grep + `search_similar_code` → skeleton → 100-line window). It must list ≥3 candidate files with evidence before choosing |
| Right place, wrong/incomplete patch ("coherence collapse") | 60-69% of failures edit the correct functions (search snippet) | Reviewer checks every PR sentence. Grep all call sites of changed symbols. `get_code_neighbors` on the edited function to find sibling hunks |
| Destroying a correct patch later | 5 gold-identical patches destroyed, recovered by checkpointing (search snippet) | `git diff > /tmp/best.diff` after each verified state. Rule: after the tests pass, only submit |
| Broken syntax / bad edit application | Removing lint-guarded edit: 18.0→10.3% (search snippet). Aider: no flexible patching gives 9x edit errors (README/blog) | `py_compile` + pyflakes after every edit (skill script). `old_string` copied from a fresh read. Small hunks. No whole-file rewrites |
| Lazy elision (`# ... rest unchanged`) | Aider laziness benchmark (README/blog) | Search/replace only. Forbid placeholders. The Reviewer scans the diff for large deletions |
| Looping (rereading files, rerunning tests) | Documented for SWE-agent-LM-32B. Failed runs are 12-82% longer (search snippet) | Prompt budget: "max ~20 actions. If you ran the same command twice, change strategy". `LoopAgent max_iterations` caps. Notes file of what was tried |
| Context overflow at 32k | Full history worse than last-5 observations (15.0 vs 18.0, search snippet) | Cap every command (`| head -50`). Skeletons, not files. Sub-agents return ≤300-token summaries. Rely on 15-event compaction plus a notes file |
| Tool-call format errors (open models) | Qwen3-32B 42% tool error rate (search snippet). Moatless uses ReAct for open models (README/blog) | Few tools per agent, one example call per tool in the prompt, short argument schemas. Test the Gemma tool parser in vLLM on long outputs |
| Modifying tests/config, leftover repro files | SWE-agent review_on_submit, mini-swe-agent rules (README/blog) | Repro scripts in `/tmp` only. Pre-submit `git status --porcelain` check. `git checkout -- tests/` |
| Vague PR text ("fix fonts") | Our data. No external study found | Localizer mines the repo for the noun (grep across code, config, assets) and checks recent `git log -S`/`git log --oneline -- path` for related history. It commits to the smallest plausible change |
| Timeouts (300s) on test suites | Tool limit | Run a single test node (`pytest -x -q file::test -p no:cacheprovider`) with `timeout 120`. Never run the full suite |

---

## 4. Sources

- SWE-agent README: https://github.com/SWE-agent/SWE-agent (README/blog)
- SWE-agent default config: https://raw.githubusercontent.com/SWE-agent/SWE-agent/main/config/default.yaml (README/blog)
- SWE-agent ACI ablations (NeurIPS paper, via snippet): https://proceedings.neurips.cc/paper_files/paper/2024/file/5a7c947568c1b1328ccc5230172e1e7c-Paper-Conference.pdf ; https://www.alphaxiv.org/overview/2405.15793
- SWE-agent review_on_submit docs: https://swe-agent.com/latest/reference/agent_config/ (search snippet)
- mini-swe-agent: https://github.com/SWE-agent/mini-swe-agent ; config https://github.com/SWE-agent/mini-swe-agent/blob/v2.2.1/src/minisweagent/config/benchmarks/swebench.yaml (README/blog)
- Agentless: https://github.com/OpenAutoCoder/Agentless (README/blog); paper https://arxiv.org/abs/2407.01489 (search snippet)
- AutoCodeRover: https://github.com/AutoCodeRoverSG/auto-code-rover ; https://arxiv.org/abs/2404.05427 (search snippet)
- Moatless Tools: https://github.com/aorwall/moatless-tools (README/blog)
- SWE-Search: https://arxiv.org/abs/2410.20285 (search snippet)
- Aider edit formats / unified diffs / repo map / SWE-bench Lite: https://github.com/Aider-AI/aider/blob/main/aider/website/docs/more/edit-formats.md ; https://raw.githubusercontent.com/Aider-AI/aider/main/aider/website/docs/unified-diffs.md ; https://github.com/Aider-AI/aider/blob/main/aider/website/docs/repomap.md ; https://github.com/Aider-AI/aider/blob/main/aider/website/_posts/2024-05-22-swe-bench-lite.md (README/blog)
- OpenHands condenser: https://www.openhands.dev/blog/openhands-context-condensensation-for-more-efficient-ai-agents (search snippet)
- OpenHands LM 32B: https://www.openhands.dev/blog/introducing-openhands-lm-32b----a-strong-open-coding-agent-model (search snippet)
- Devstral: https://mistral.ai/news/devstral/ (search snippet)
- LocAgent: https://github.com/gersteinlab/LocAgent (README/blog); https://aclanthology.org/2025.acl-long.426/ (search snippet)
- RepoGraph: https://github.com/ozyyshr/RepoGraph ; https://arxiv.org/abs/2410.14684 (search snippet)
- CodexGraph: https://laptype.github.io/CodexGraph-page/ ; https://aclanthology.org/2025.naacl-long.7/ (search snippet)
- CodeRAG: https://arxiv.org/abs/2504.10046v1 (search snippet)
- SWE-Fixer: https://aclanthology.org/2025.findings-acl.62/ (search snippet)
- Kimi-Dev: https://moonshotai.github.io/Kimi-Dev/ ; https://arxiv.org/abs/2509.23045 (search snippet)
- SWE-smith / SWE-agent-LM-32B: https://github.com/SWE-bench/SWE-smith (search snippet)
- Diff-XYZ edit-format benchmark: https://arxiv.org/abs/2510.12487 (search snippet)
- Coherence Collapse: https://arxiv.org/abs/2603.24631 (search snippet)
- Success/failure trajectory study: https://arxiv.org/html/2511.00197 (search snippet)
- SWE-EVO failure taxonomy / tool-error rates: https://arxiv.org/html/2512.18470v5 (search snippet)
- TestPrune (regression tests for issue resolution): https://arxiv.org/html/2510.18270v2 (search snippet)
- Bash-only open-model numbers: https://sambanova.ai/blog/are-llms-truly-solving-software-problems ; https://huggingface.co/ricdomolm/mini-coder-4b (search snippet)
- Gemma 3 27B on SWE-Bench Pro: https://labs.scale.com/leaderboard/swe_bench_pro (search snippet)
