# 03 — Context management, code-graph navigation, and Gemma 4 / ADK specifics

Scope: how to keep a Gemma 4 31B INT4 agent on track inside a **32,768-token** window, how to use the
competition's graph/embedding tools well, and which Gemma 4 / ADK details affect our YAML.

Evidence tags:
- **(source)**: read in code. `google/adk-python` main (v2.9.2, cloned 2026-09-24) or our the official harness guide.
- **(docs/README/blog)**: read on the page itself.
- **(search snippet)**: seen only in a search-engine snippet, so treat numbers as approximate.
- **(forum)**: Kaggle competition discussion, read via the Kaggle API.

arxiv, HF, openreview, adk.dev, ai.google.dev, developers.googleblog.com, blog.jetbrains.com and kaggle.com
(web) were blocked. **Caveat:** the harness pins an ADK version from the wheelhouse that I could not inspect. The
ADK behaviour below comes from current `main`. Confirm it against the pinned wheel before relying on it.

---

## 1. Most actionable for us (10 bullets)

1. **Assume there is no useful automatic compaction. Budget the context ourselves.** The harness sets
   `compaction_interval=15, overlap_size=2, token_threshold=32768, event_retention_size=5` (source: HARNESS_README §7.2).
   In ADK `compaction_interval` counts *"new user-initiated invocations"*, not events (source:
   `apps/_configs.py`). Sliding-window compaction runs only *after* an invocation finishes (source:
   `runners.py::_run_post_invocation_compaction`). In our harness a new invocation happens only on a
   nudge, so it would take roughly 15 nudges to trigger. Token-threshold compaction fires only when the observed
   `prompt_token_count >= 32768`. vLLM rejects `prompt + max_tokens > 32768` before that can happen (our
   `sampling.yaml` comment says the same). **Conclusion:** a long single trajectory will hit a context error, not a
   summary. Plan for about 24k of history with `max_output_tokens: 8192`, minus the system prompt, the tool schemas and the first message.
2. **Rough token budget:** `read_file` returns up to 150 lines / 10,000 chars, about 2.5k tokens. `run_command` returns up to 5,000 chars,
   about 1.3k (source: HARNESS_README §5.2). ADK's own estimator uses chars/4 (source: `compaction.py`). So the root agent
   can hold only about **8–10 full file reads** in total. Prompt rules: read 40–80-line windows around grep hits, pipe
   commands through `| head -40`, and call `search_similar_code` with `k=3..5`, because every result carries the full `code` of the node.
3. **Use AgentTool sub-agents as the memory mechanism, but test `skip_summarization: true`.** AgentTool runs the
   sub-agent in a **fresh session**, so none of its reads enter the parent history. Only its final text comes back (source:
   `tools/agent_tool.py`). This is our only real context isolation. **Gotcha:** `skip_summarization=True` makes the tool-response
   event `is_final_response()` (source: `events/event.py`), and `BaseLlmFlow.run_async` breaks on a final
   response (source: `base_llm_flow.py:362`). The root agent's turn therefore **ends right after every analyzer call**. The
   harness then sends a "Please continue…" nudge. That nudge is harmless, because a turn with a tool call resets the nudge counter, but
   it adds a user message each time and is exactly what advances the invocation-based compaction counter. Run A/B with
   `skip_summarization: false`: the parent then gets one more LLM call that sees the result as a function response.
4. **Make the analyzer return a compact, structured verdict.** Its instruction should require at most about 300 tokens:
   ranked `file:line` list, the symbols involved, a root-cause hypothesis and the exact snippet to edit. SWE-agent,
   OpenHands and Anthropic all converge on the same idea: keep the goal and the decisions, drop the raw observations. The Complexity-Trap study found
   plain observation masking matched LLM summarization at about 50% lower cost (docs/README: JetBrains repo). In our setup the
   AgentTool boundary *is* the masking.
5. **Treat the graph as a callers/callees expander, not a search engine, and know its holes.** Forum audit of the
   129 training tasks (forum #742911): the graphs contain **only `calls` edges**, **no module nodes**, and **no async
   functions or methods** (0 of 305 present; the missing ones are in fastapi and httpx). Embeddings are keyed to the same nodes. 16 of
   121 reference fixes touch an async function the graph lacks. Prompt rule: *"if `get_code_neighbors` says the node
   was not found, or the code is `async def`, fall back to `git grep -n`."* Leave out `edge_type`. The README
   suggests `"CALLS"` while the data uses `calls`, so the filter could silently match nothing.
6. **`search_similar_code` is "more like this symbol", not free-text search.** The query is resolved against node keys
   and suffixes, then compared by cosine similarity to all nodes (source: HARNESS_README §6.3). Use it only with a
   symbol name already seen in grep or skeleton output, to find sibling implementations such as other `send`/`encode`
   overloads. Use `git grep` for identifiers from the PR text. This is AutoCodeRover-style structural search: exact
   class/method lookups first, then graph expansion (RepoGraph ego-graphs: +2.34 absolute on Agentless, search snippet).
7. **Sampling: test Google's recommended setting against our 0.3.** Model card: `temperature=1.0, top_p=0.95, top_k=64`
   "across use cases" (search snippet of the ai.google.dev model card). An Unsloth HF thread is titled "Gemma 4 seems to work best
   with high temperature for coding" (search snippet). A Gemma-4-12B 4-bit thread reports a deterministic
   `thought\n thought\n…` **degenerate loop on long agent prompts at every temperature** (search snippet). Our model is
   INT4 with long prompts, so check traces for this loop. `presence_penalty`/`frequency_penalty` are allowed fields
   (source: HARNESS_README §2.4).
8. **Keep thinking on but short. Our own prompt must enforce the cap.** Harness defaults: `thinking_budget` 4096,
   `max_output_tokens` 16384. Thinking can be disabled with `include_thoughts:false` or `thinking_level:"NONE"` (source: HARNESS_README).
   The ADK `LiteLlm` request builder forwards only `temperature, max_output_tokens, top_p, top_k, seed,
   stop_sequences, presence_penalty, frequency_penalty` (source: `models/lite_llm.py` ~L3025) and never reads
   `thinking_config`. The harness therefore has to translate it itself, and I could not verify that it does. The vLLM Gemma 4 recipe has **no
   budget knob**: thinking is on/off via `chat_template_kwargs.enable_thinking` (docs/README: vllm recipes). The
   budget may be only nominal. Enforce brevity in the prompt ("≤5 sentences of thought, then a tool call"). Gemma's own
   guidance is to instruct shorter thinking (search snippet), and the harness nudge messages say the same.
9. **Small edits and explicit exits.** Truncated `<|tool_call>` (a big thought plus a big `edit_file`) is the documented
   failure mode (source: HARNESS_README §10.1). Prompt rules: one hunk per `edit_file`, `old_string` 3–10 lines. The run ends only through
   `submit_patch` or text-only turns (after more than 3 nudges in a row, the session ends), so *"Every turn must end in a tool call until
   you call submit_patch."* A text-only "I will now…" message ends the ADK turn (source: `base_llm_flow.py`).
10. **Budget-driven stopping and loop detection in the prompt.** About 6 min per task (12 h / ~120 tasks) is roughly 15–30 LLM
    calls. Rules: call `get_status` (free) every ~8 tool calls; stop exploring after 2 consecutive reads that add
    nothing new; never repeat an identical command; if the same test fails twice with the same error, change
    hypothesis or submit. Always submit *something*: a patch is extracted even without `submit_patch`, and partial fixes are graded
    (source: harness_notes).

---

## A. Context management and long-horizon agents under a small window

**Observation handling.**
- SWE-agent `last_n_observations` keeps actions and thoughts but replaces older tool outputs with "Old environment output: (n lines
  omitted)". The paper kept the last 5 observations and used a 100-line file viewer (search snippet: swe-agent.com docs, dev.to).
  In SWE-agent's ablations, a 100-line window beat 30 lines and whole-file display (see 01_agent_scaffolds.md).
- JetBrains "The Complexity Trap" (NeurIPS DL4Code 2025): observation masking roughly halves cost and matches or slightly
  beats LLM summarization. With Qwen3-Coder 480B, masking gave +2.6% solve rate over unmanaged context at 52% lower cost (search snippet).
  A hybrid of masking and summarization saved a further 7–11% cost (docs/README: github JetBrains-Research/the-complexity-trap). They
  also note that summarization can *lengthen* trajectories because it hides the signals the agent would use to stop (search snippet, blog).
- OpenHands `LLMSummarizingCondenser` is the default. On Verified with 100 iterations it resolved 200 tasks vs 203 for the baseline, with flat 8 s latency
  vs 12–16 s (search snippet, openhands.dev blog). Defaults cited as max_size 80/120, keep_first 2–4 (search snippet,
  inconsistent). Lesson: condensation buys throughput and length, not accuracy.
- Anthropic "Effective context engineering": the three tools are compaction, structured note-taking (memory outside the window), and
  sub-agents that return condensed results. Tool-result clearing is "one of the safest, lightest-touch forms of
  compaction". Just-in-time retrieval means keeping references (paths, symbols), not content (search snippet).
- Chroma "Context Rot": all 18 models tested degrade as input grows, and degrade more with distractors semantically near
  the target (search snippet). For us, several similar-looking functions in context are worse than one precise one, which argues
  for small `k` and narrow windows.

**What ADK actually does (source, adk-python main):**
- The `EventsCompactionConfig` validator requires `token_threshold` and `event_retention_size` together, and `compaction_interval` and
  `overlap_size` together. When both pairs are set, the token path wins for that turn.
- The token path runs **before each model request** (`CompactionRequestProcessor`), using the last observed
  `prompt_token_count` from this agent's own events (sub-agent counts are excluded). It falls back to chars/4.
- The split never orphans a function response: it "shifts the split earlier so matching function call events are retained
  together with their responses".
- The default summarizer prompt asks the model to restate the user request, key decisions, and unresolved tasks, and to list exact
  tool names (`apps/llm_event_summarizer.py`). It would use the same Gemma model.
- `include_contents: none` gives an agent only "the current user input + tool calls and responses from the current turn",
  where a turn starts at a real user message or another agent's message (`_contents.py`). This is useful for a Fixer that
  should see only `{localization}` state from a previous `output_key`, not the explorer's history.
- The harness exposes `output_key` and ADK templating (`{key}` / `{key?}`), so a Localizer to Fixer handoff through
  session state is possible declaratively (source: HARNESS_README §2.3; harness_notes on `{hints?}`).

**Stopping, step budgets and loops.** mini-swe-agent's SWE-bench config uses a step limit of 250 (01_agent_scaffolds). We
cannot afford that. The harness's own budget warning appears only when `tool_calls >= 20` and 10 or fewer calls remain,
and only if a tool-call budget is set (source: HARNESS_README §6). `LoopAgent` has no `exit_loop` here, because only harness tools
and `agent_tool` are allowed (source: competition rules). A LoopAgent therefore runs to `max_iterations`, and it is unclear
whether the harness stops mid-loop after `submit_patch` (it checks at turn end). Avoid LoopAgent for the main loop unless tested.

**Thought history.** Gemma guidance: in multi-turn chat, strip previous thoughts, but *within* a turn that has tool calls
thoughts must NOT be removed. To prevent cyclical reasoning in long agents, "extract, summarize, and feed the model's
previous thoughts back … as standard text" (search snippet, ai.google.dev thinking page). ADK's LiteLlm replays prior
thought parts as `reasoning_content` on assistant messages (source: `lite_llm.py` ~L1493). Whether vLLM's Gemma 4 template
drops them is unverified. That decides whether thoughts eat our history budget. **Test this by logging prompt tokens.**

---

## B. Code graphs and embeddings for repository navigation

- **Agentless** localizes hierarchically: files, then classes/functions, then edit lines. It merges LLM-picked files with embedding
  retrieval. It reached 27.3% on Lite originally (search snippet; more detail in 01).
- **AutoCodeRover** uses AST-backed APIs (`search_class`, `search_method_in_class`, `search_code_in_file`, …) with
  *stratified* retrieval: issue keywords → a few API calls → refine. The reason given is that dumping everything overflows context
  and confuses the model (search snippet).
- **RepoGraph** (ICLR 2025) uses line-level def/ref graphs with k-hop ego-graph retrieval as a plug-in action. Results: +2.66 absolute for RAG
  (a 99.6% relative gain), +2.34 for Agentless (29.67% Lite), and a claimed 32.8% average relative gain (search snippet).
  Graphs help most when added to a pipeline that already localizes reasonably. They amplify good localization rather than replace it.
- **LocAgent** (ACL 2025) uses a heterogeneous graph (contain/import/invoke/inherit) with three tools: SearchEntity,
  TraverseGraph and RetrieveEntity. File Acc@5 reaches 94.16% and function Acc@10 77.37% on Lite (search snippet). Design points that matter to us:
  *adaptive output formatting to prevent context overflow* (fold results to signatures when there are many) and an
  *expanded tree format* for traversal output (search snippet). Our tools return raw JSON with full `code`, so we have to
  approximate this with small `k`/`max_neighbors` and prompt discipline.
- **CodexGraph** (NAACL 2025) uses a Neo4j graph with a separate translator agent that writes Cypher. It scored 22.96% on SWE-bench Lite, about
  AutoCodeRover level (search snippet). Lesson: a flexible query language did not beat simple structured search.
- **Aider repo map** runs tree-sitter defs/refs → file graph → *personalized* PageRank biased to the symbols in the current
  chat → binary-search packing into about 1,024 tokens of signatures (search snippet). **This is the missing piece we can
  build as a Skill script.** A `repo_map.py` in `skills/*/scripts/` could run `ast` over `/workspace`, rank by PageRank
  seeded with identifiers from the problem statement, and print about 60 lines of `path: class/def signatures`. It would run
  inside the sandbox via `run_skill_script` and cost one tool call. It would cover the async functions the graph misses.
- **When graph tools don't help:** (a) the symbol isn't in the graph (async, module-level code, config/constants, new
  files); (b) the PR text contains no identifier, and there is no NL embedding query (our embeddings take no text);
  (c) hub nodes: `get_code_neighbors` on a popular helper returns up to 50 neighbours of noise. Best practices for exposing
  graph tools: take IDs from grep or the map first, then expand one hop; ask for at most about 10 neighbours; use
  `get_code_subgraph` only on 3–8 candidate symbols to check whether they connect (a cheap check that two edit sites
  belong together); never paste node `code` you already read.
- **Our data (forum #742911, #742882):** 129 training tasks over fastapi, rich, requests and httpx. Graph node IDs are fully qualified
  (`fastapi.routing._prepare_response_content`). Half the downloaded graph/npz files are 0 bytes because the hard links were lost in the zip.
  The code-intelligence tools and the prompt section are enabled only when the files are over 100 bytes (source: HARNESS_README §5.2), so
  **local evals may silently run without graph tools**. Repair the files before any graph-tool ablation.

---

## C. Gemma 4 and Google ADK specifics

**Gemma 4 format (search snippets of ai.google.dev prompt-formatting / function-calling pages).**
- Thinking is enabled by `<|think|>` at the start of the system prompt. Output format: `<|channel>thought\n…<channel|>` then the answer.
- Tool calls use `<|tool_call>call:NAME{key:<|"|>str<|"|>,n:30}<tool_call|>`. There are six tool special tokens (`<|tool>`,
  `<|tool_call>`, `<|tool_result>` and their closers).
- Arguments use a custom encoding, not JSON. Long string arguments (`edit_file.new_string`) are where truncation hurts.
- vLLM flags: `--tool-call-parser gemma4 --reasoning-parser gemma4 --enable-auto-tool-choice` plus
  `tool_chat_template_gemma4.jinja`. Thinking is off by default and is enabled per request with
  `chat_template_kwargs: {enable_thinking: true}`. There is no thinking-budget parameter (docs/README: vllm-project/recipes Gemma4.md).
- Official QAT W4A16 checkpoints exist for the dense models (same source).
- Known vLLM issues: the reasoning parser can fail to separate `reasoning_content` when `<|channel>` tokens are stripped (#38855,
  search snippet), and `--reasoning-parser gemma4` with thinking off bypasses structured-output grammar (#39130, docs/README). The second
  doesn't affect us, because we don't use response_schema.

**Capability numbers (search snippets, unverified).** Gemma 4 31B IT: SWE-bench Verified 53.92% (vals.ai
snippet; that scaffold likely used the full 128k context), τ2-bench 86.4% vs 6.6% for Gemma 3 27B. Expect far lower numbers at 32k INT4 with
6 minutes per task.

**ADK Agent Config as compiled by `adk-submission` (source: HARNESS_README §2.3, our submission).**
- `LlmAgent` fields: `name, model, adapter, description, instruction, tools, skills, sub_agents, output_key,
  include_contents ("default"|"none"), disallow_transfer_to_parent/peers, generate_content_config`.
- Also available: `SequentialAgent`, `ParallelAgent`, `LoopAgent (max_iterations 1..500)`.
- AgentTool syntax: `agent_tool: {config_path: ..., skip_summarization: true}`.
- Upstream ADK's own form is `- name: AgentTool\n  args: {agent: {config_path: ...}, skip_summarization: False}`
  (source: `contributing/samples/tools/tool_agent_tool_config/root_agent.yaml`).
- `generate_content_config` may not contain `tools, system_instruction, http_options, safety_settings, response_schema`.
  Upstream LiteLlm forwards `http_options.extra_body` (which is where `chat_template_kwargs` would go), but that route is blocked.
- Upstream `AgentToolConfig` = `agent`, `skip_summarization: bool = False`, `include_plugins: bool = True` (source).
- The model binding is `LiteLlm(model="openai/<served>", api_base="http://127.0.0.1:8000/v1", num_retries=5)`
  (source: HARNESS_README §3). Upstream docs say Agent Config supports "Gemini models" only. The harness overrides this.
- `ParallelAgent` sub-agents run "in isolated branches". This could run two localizers (grep-first vs graph-first) and merge
  their `output_key`s, but it doubles GPU load on a shared vLLM.
- The context cache is `min_tokens 2048, ttl 1800s, cache_intervals 10` (harness). vLLM prefix caching rewards a **stable
  prefix**: keep the system prompt fixed, with no timestamps or state interpolation early in the instruction.

**ADK Skills.** `SkillToolset` exposes `list_skills` (L1: name + description always in context), `load_skill` (L2: full
SKILL.md body), `load_skill_resource` (L3: `references/`/`assets/` files), plus `run_skill_script` for `scripts/`
(search snippet: google/adk-python #4925, googleblog). Our harness uses `resources/` (competition Evaluation page). The value
for us is **progressive disclosure**: only descriptions cost tokens until loaded. Keep each SKILL.md body at about 500
tokens or less, put long recipes in resources, and make scripts print compact output. Script runtime counts against the time budget
(competition rules).

---

## 4. Open questions to test empirically

1. Does any compaction event ever occur in our traces (look for `EventCompaction` in the ATIF traces)? What happens at
   overflow: a vLLM 400, a retry, or an agent error? Measure the prompt tokens at the first user message (system prompt, tool schemas,
   skill list, 150-line `find` listing).
2. Is `thinking_config.thinking_budget` enforced at all? Compare the reasoning-token counts in traces for budget 512 vs 4096.
   Are prior thoughts replayed in the prompt (tokens growing faster than visible content)?
3. `skip_summarization: true` vs `false` on the analyzer: solve rate, nudge count, total LLM calls.
4. Temperature 1.0/0.95/64 (the Google default) vs 0.3 vs 0.6. Log the rate of degenerate thought loops.
5. Do the graph tools help at all? Ablate: (a) none; (b) graph only; (c) grep plus a `repo_map` skill script; (d) all. Measure
   file Hit@1/Hit@3 against reference patches on the 129 training tasks, after repairing the empty graph files.
6. Localizer to Fixer with `include_contents: none` and `{localization}` state vs a single agent with an analyzer tool.
7. Optimal `max_output_tokens` (6k/8k/12k) against the history it takes away, and the truncated-tool-call rate.
8. Does `search_similar_code` with k=3 find the edited function's siblings often enough to justify a call?

---

## 5. Sources

- Competition pages (data description, evaluation, harness rules), read via the Kaggle API: https://www.kaggle.com/competitions/gemma-4-developer-agent
- Forum #742911 (empty files, no async, only `calls` edges): https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742911
- Forum #742882 (harness wheelhouse): https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742882
- Local: the official harness guide, `docs/harness_notes.md`, `submission/*.yaml`
- ADK source: https://github.com/google/adk-python (`apps/_configs.py`, `apps/compaction.py`, `apps/llm_event_summarizer.py`, `runners.py`, `flows/llm_flows/base_llm_flow.py`, `flows/llm_flows/context/_contents.py`, `flows/llm_flows/context/_compaction.py`, `events/event.py`, `tools/agent_tool.py`, `models/lite_llm.py`, `agents/llm_agent_config.py`)
- ADK docs source: https://raw.githubusercontent.com/google/adk-docs/main/docs/context/compaction.md, https://raw.githubusercontent.com/google/adk-docs/main/docs/agents/config.md
- ADK skills: https://github.com/google/adk-python/issues/4925, https://developers.googleblog.com/developers-guide-to-building-adk-agents-with-skills/ (snippet)
- Gemma 4 model card: https://ai.google.dev/gemma/docs/core/model_card_4 (snippet); function calling: https://ai.google.dev/gemma/docs/capabilities/text/function-calling-gemma4 (snippet); thinking: https://ai.google.dev/gemma/docs/capabilities/thinking (snippet); prompt formatting: https://ai.google.dev/gemma/docs/core/prompt-formatting-gemma4 (snippet)
- vLLM Gemma 4 recipe: https://github.com/vllm-project/recipes/blob/main/Google/Gemma4.md ; issues https://github.com/vllm-project/vllm/issues/39130 , https://github.com/vllm-project/vllm/issues/38855 (snippet)
- HF threads (snippets): https://huggingface.co/google/gemma-4-12B-it/discussions/41 , https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/discussions/21
- Gemma 4 31B benchmarks (snippet): https://www.vals.ai/models/google_gemma-4-31b-it
- The Complexity Trap: https://github.com/JetBrains-Research/the-complexity-trap ; https://blog.jetbrains.com/research/2025/12/efficient-context-management/ (snippet)
- OpenHands condenser: https://www.openhands.dev/blog/openhands-context-condensensation-for-more-efficient-ai-agents (snippet), https://docs.openhands.dev/sdk/guides/context-condenser (snippet)
- SWE-agent history processors: https://swe-agent.com/latest/reference/history_processor_config/ (snippet)
- Anthropic context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (snippet)
- Chroma Context Rot: https://www.trychroma.com/research/context-rot (snippet)
- RepoGraph: https://github.com/ozyyshr/RepoGraph (snippet); LocAgent: https://github.com/gersteinlab/locagent , https://aclanthology.org/2025.acl-long.426.pdf (snippet); CodexGraph: https://aclanthology.org/2025.naacl-long.7/ (snippet); AutoCodeRover: https://arxiv.org/abs/2404.05427 (snippet); Agentless: https://github.com/OpenAutoCoder/Agentless (snippet)
- Aider repo map: https://aider.chat/2023/10/22/repomap.html (snippet)
- Public competition scaffold: https://github.com/happyc0der/gemma-swe-agent (README only; no results yet)
