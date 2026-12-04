# 05. What the official harness source actually does

Source read: swegemma 0.2.7, adk_submission 0.2.11, adk_eval_core 0.1.0, google-adk 1.36.1 (plus litellm 1.102.1 from the same env). Citations use these prefixes:

| Prefix | Path |
|---|---|
| `SG/` | `scratchpad/wheelhouse/src_swegemma/swegemma/` |
| `AS/` | `scratchpad/wheelhouse/src_adk_submission/adk_submission/` |
| `AE/` | `scratchpad/wheelhouse/src_adk_eval_core/adk_eval_core/` |
| `ADK/` | `scratchpad/harnessenv/lib/python3.11/site-packages/google/adk/` |

"Verified by probe" means I compiled `submission/` with the real `compile_submission`, `setup_gemma_model_registry` and `build_submission_limits`, then ran one ADK turn against a fake `LiteLLMClient.acompletion` to capture the exact request payload. The probe scripts are `scratchpad/probe_compile.py` and `probe_run.py`.

What the source cannot tell us: the Kaggle scoring entry point (`metric/scoring.py`, which the README cites) is **not in the wheel**. The following are therefore not determinable from source: how `eval_config.yaml` is parsed, the real per-task budgets, whether `EventsCompactionConfig` or `ContextCacheConfig` are actually passed, the vLLM flags (`--reasoning-parser`, `--tool-call-parser`), and whether Docker or the subprocess sandbox is used. Where this report relies on the official harness guide, it says so.

---

## 0. Actionable list (ranked by expected impact)

1. **A context overflow gives the task a score of zero, even when a patch was already submitted.** A vLLM 400 error ("maximum context length") is not retryable (`AE/plugins/retry_plugin.py:54-117`: 400 and `ContextWindowExceededError` match no rule). ADK re-raises it (`ADK/flows/llm_flows/base_llm_flow.py:415-418`). The only `except` inside the loop catches `TimeoutError` and `LlmCallsLimitExceededError` (`SG/harness/agent_runner.py:741`). Every other exception jumps to `except Exception` at `agent_runner.py:799`, which skips both `agent_patch = context.submitted_patch` (`:758`) and the on-disk fallback diff (`:760-795`), so `run_agent_sandbox` returns `agent_patch=''` (`:209, :812`). Nothing compacts the history either (see §5). Treat "never exceed prompt + max_output_tokens ≤ 32,768" as the top design constraint.
2. **Use `max_turns` (and optionally `max_tool_calls`) in `eval_config.yaml` to stop the run before it overflows.** Running out of turns raises `LlmCallsLimitExceededError` (`RunConfig(max_llm_calls=remaining)`, `agent_runner.py:516`). It is caught (`:741-753`) and the on-disk diff is kept (`:760-776`). That is a safe stop, where an overflow is a zero. Measure prompt tokens per turn locally, then set `max_turns` a few turns below the typical overflow point. Setting `max_tool_calls` ≥ 20 also turns on the `budget_warning` field (`SG/tools/base.py:34-56`), and the tool budget also ends the loop (`agent_runner.py:647-660`). Note that `max_turns` counts sub-agent LLM calls too (§3).
3. **`include_thoughts: false` turns Gemma's thinking OFF entirely, and `thinking_budget` does nothing.** The harness bridge maps `include_thoughts:false` to `extra_body.chat_template_kwargs.enable_thinking=False` (`AS/resolvers/generation.py:92-108`). ADK's LiteLlm forwards only temperature, max_output_tokens (as `max_completion_tokens`), top_p, top_k, stop and the two penalties (`ADK/models/lite_llm.py:1945-1966`), so `thinking_budget` never reaches vLLM. Verified by probe: the root agent sends `enable_thinking: False`, and `code_analyzer` sends `True`. Decide this on purpose and A/B it. If thinking is enabled, its length is bounded only by `max_output_tokens`.
4. **The patch that counts is the one from the LAST `submit_patch` call.** `submit_patch` stores a diff snapshot (`SG/tools/execution.py:81-94`). The loop stops only when that invocation ends (`agent_runner.py:569-579, 635-637`). Edits made after the last `submit_patch` are lost. Prompt rule: call `submit_patch` alone in its own reply, never next to an edit. After it, reply with one sentence of text and make no more tool calls. If you edit again, call `submit_patch` again.
5. **Set `skip_summarization: false` on `code_analyzer`, or drop the sub-agent.** When `skip_summarization` is true, the tool's response event counts as final (`ADK/events/event.py:91-92`), so ADK stops the root invocation right after the analyzer returns (`base_llm_flow.py:872`). The harness then sees a turn without a submitted patch and injects the generic nudge "Please continue your work using the available tools, or call submit_patch…" (`agent_runner.py:711-715`). Each analyzer call therefore costs one extra user message and one extra invocation. The comment in our `agent.yaml` is wrong: the sub-agent *always* runs in its own fresh session (`ADK/tools/agent_tool.py:241-260`). `skip_summarization` only decides whether the root model gets to continue within the same invocation.
6. **Always pipe `run_command` output through `2>&1 | tail -n N`, not `head`, for test and traceback output.** The harness keeps only the FIRST 5,000 characters of stdout and stderr (`execution.py:49-51`), which cuts off pytest's summary. On a non-zero exit it sends stderr twice, in `error_message` and in `details.stderr`, plus stdout (`execution.py:53-62`), so up to about 15,000 characters. Ending the command with `| tail` makes the exit code 0, which gives a single `ok_response` (`:64-68`). Each command runs in a fresh `bash -c` (`SG/sandbox/docker.py:705-708`), so `cd` and exported variables do not carry over between calls.
7. **`search_similar_code` does not embed the query text.** It resolves the query as a node name (exact, then `.`/`;` suffix, then case-insensitive, then substring; `SG/graph/graph_utils.py:149-204`) and reuses that node's stored vector (`SG/graph/retrieval_utils.py:334-372`, `embedding_utils.py:196-211`). A sentence usually returns `count: 0`. A short word can substring-match an unrelated node. Each result carries the node's full `code` with no truncation (`SG/tools/graph.py:136-148`), so the default `k=10` can overflow the context (see item 1). Use `k ≤ 3` and pass bare symbol names.
8. **Omitting `max_output_tokens` gives you 16,384 by default** (`SG/config.py:63-66`), which caps the prompt at about 16k tokens. Always set it explicitly on every agent. Consider 4,096–6,144 for the root agent when thinking is off: each 1k of output budget you give up is 1k more room for history.
9. **Keep `timeout_seconds` in `eval_config.yaml` generous.** It maps to `harness.command_timeout_seconds` (`SG/config.py:179-183`), and the grading pytest in Container B runs with that same timeout (`SG/harness/verification.py:498-503`). A low value such as the sample's 60 can time out the verification tests. This assumes the unseen parser maps the key to `EvalConfig.timeout_seconds`; the names match exactly (`config.py:105`).
10. **Tell the agent which edits are thrown away before grading.** Any file the patch touches whose name is `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg`, `*.pth`, `test_*.py` or `*_test.py`, or any `.py` file under a directory named `test`, `tests` or `testing`, is reset or removed (`verification.py:60-83, 389-415`). A fix that needs a `pyproject.toml` or `setup.cfg` change is therefore lost. So is a source edit inside a package directory named `testing/`.
11. **Keep `{identifier}` out of the root instruction.** ADK substitutes the pattern `{+[^{}]*}+` from session state (`ADK/utils/instructions_utils.py:124`). State holds only `problem_description`, plus `hints` when hints are non-empty (`agent_runner.py:392-397`). `{hints}` without `?` raises `KeyError` on tasks without hints, and that crash scores zero (item 1). Double braces do not escape. `{problem_description}` in the root instruction just repeats the user message. It is useful only in the sub-agent, which never sees the conversation.
12. **The skill costs about 350 tokens of system prompt plus 4 tools, and the model never sees its description.** Verified by probe: the system prompt is 8,377 chars with the skill and 7,042 without. The tools list grows by `list_skills`, `load_skill`, `load_skill_resource` and `run_skill_script` (`ADK/tools/skill_toolset.py:938-943`). Because `ListSkillsTool` is registered, the skills XML is *not* added to the prompt (`skill_toolset.py:1068-1073`). Unless an A/B shows a gain, inline the few useful lines into `system.md` and drop the skill.
13. **Tool results are JSON-encoded twice.** The tool returns a JSON string. ADK wraps it as `{'result': str}` (`ADK/flows/llm_flows/functions.py:1117`) and LiteLlm serializes it again (`lite_llm.py:546-560`). Every `"` and newline inside file content is escaped twice, so code-heavy outputs cost noticeably more tokens than the raw text. Read narrow ranges.
14. **`read_file` returns content without line numbers**, at most 150 lines or 10,000 characters (`SG/tools/workspace.py:114-135`). Use `grep -n` or `sed -n 'a,bp'` when line numbers matter. `edit_file` falls back to whitespace-flexible and then regex matching, which re-indents `new_string` (`AE/editing/edit.py:138-305`). Check `strategy` in the response, and run `py_compile` whenever it is not `exact`.
15. **Scratch files belong in `/tmp`.** When `submit_patch` is never called, the fallback runs `git add -N .` and diffs everything untracked except `__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.egg-info/`, `build/`, `dist/`, `.coverage` and `.adk_exec_*.py` (`agent_runner.py:763-767`, `container_setup.py:498-503`). A stray `/workspace/*.py` becomes part of the graded patch. The same exclude rules mean a new file created inside any directory named `build/` or `dist/` never appears in the diff.

---

## 1. The initial prompt, exactly

### 1.1 Where each piece goes

| Piece | Role sent to vLLM | Source |
|---|---|---|
| Our `instruction` after state injection, then `You are an agent. Your internal name is "<name>". The description about you is "<description>".`, then the SkillToolset instruction (only if skills are declared) | **system** (one message) | `ADK/flows/llm_flows/instructions.py` (`_build_instructions`: agent instruction goes to `append_instructions`), `ADK/flows/llm_flows/identity.py:37-39`, `ADK/tools/skill_toolset.py:1062-1082`, inserted as a system message at `ADK/models/lite_llm.py:1913-1919`. The probe confirmed this order. |
| `build_agent_prompt(...)` | **user** (first message of the session) | `SG/harness/agent_runner.py:416-426` |
| Nudges | **user** (a new `run_async` call) | `agent_runner.py:736-739` |

Also sent: the tool declarations in OpenAI `tools` format. For our full submission they total 8,040 characters of JSON across 14 tools (probe). Tool results come back with role `"tool"`, not `"tool_responses"`, because `"gemma4"` does not appear in `openai/gemma-4-31b-it-qat-w4a16-ct` (`lite_llm.py:814`). The trace records `agent.instruction` separately (`agent_runner.py:446-462`); this does not change what is sent.

### 1.2 `build_agent_prompt` template (`agent_runner.py:55-190`)

Parts are joined with `'\n'` (`:190`).

The harness builds the agent's first message from a fixed template (not reproduced here). In order it contains: the repo name and the problem statement; hints, only when non-empty; a task-budget block (time, tool calls, turns) for the limits that are set; execution rules (300 s command timeout, 5,000-char output cap, 150-line / 10,000-char `read_file` cap, offline environment); short generic instructions (stay in `/workspace`, verify, call `submit_patch`, end with a text reply); the three code-graph tools, only when graph files exist for the repo; and a `find -maxdepth 3` listing of the workspace.
With default `EvalConfig` values only the time allowance (60.0 minutes) appears in the budget block. Parts are joined with a single newline, so there is no blank line between the last instruction and the next header.

Instruction 3 has a variant: when `enable_sandbox_testing` is False (default True, `SG/config.py:122`), the agent is told that pytest and unittest are disabled and to verify with inline `python3 -c` assertions instead (`agent_runner.py:130-133`). In that mode pytest is replaced by an `exit 1` shim (`container_setup.py:968-1043`). Which mode the scoring run uses is not determinable; the source default is testing ENABLED.

The graph section keys on files named `{repo_short}_{base_commit}.json|.npz`, `{owner_repo}_{base_commit}`, `{owner_repo}` or `{repo_short}` (`agent_runner.py:146-173`). The graph tools stay in the tool list whether or not those files exist, because the tool list is fixed by our YAML.

### 1.3 Nudge messages (`agent_runner.py:697-715`)

The harness picks one of three messages:
- If the last assistant text contains `<|tool_call>`: "Your previous response reached the token limit before the tool call finished closing (<|tool_call|> was cut off). Do NOT repeat your prior reasoning in thought—emit your next tool call immediately, and if calling edit_file or write_file, split the change into smaller incremental edits."
- Else, if the finish reason contains `MAX_TOKENS` or `LENGTH`: "Your previous response reached the token limit while thinking before a tool call was completed. Do NOT repeat your analysis in thought—keep reasoning under a few sentences and emit your next tool call immediately, or call submit_patch when you have completed and verified your changes."
- Otherwise: "Please continue your work using the available tools, or call submit_patch when you have completed and verified your changes."

---

## 2. Loop and termination (`agent_runner.py:498-796`)

- **Structure.** The outer `while True` calls `runner.run_async(new_message=current_message, run_config=RunConfig(max_llm_calls=remaining_turns))`. Each call is one ADK invocation. Inside it, ADK keeps calling the LLM and executing tools until an event is final (`base_llm_flow.py:872`): text with no function call or response, or `skip_summarization`, or a long-running tool.
- **Inner early exit.** On a final event from the agent (author not in `{user, harness, system, tool}`) that has non-thought text, no function call or response, and `context.patch_submitted` set, the harness breaks out immediately (`:556-579`). This is the only effect of "return text after submit". Without that text, the invocation still ends at its next final response, and `:635-637` breaks because `patch_submitted` is True. **The text-only reply is not needed for scoring;** it only saves turns.
- **Checks after each invocation**, in order: turn counter reconciled from session events (`:595-633`, the max of the plugin count and the session count). If `patch_submitted`, stop (`:635`). If time is up, stop with error (`:639-645`). If the tool budget is exhausted, stop (`:647-660`). If turns are exhausted, stop (`:662-672`). If any agent error, stop (`:674`).
- **Nudges.** `max_nudges = 3` (`:499`). A turn with any function call, made while the tool budget was not yet exhausted, resets the counter (`:547-554, 677-678`). If `consecutive_nudges >= 3`, the loop stops (`:680-686`); otherwise it increments and sends a nudge. So at most 3 nudges in a row, i.e. up to 4 text-only invocations, before it gives up. Each `code_analyzer` call with `skip_summarization: true` also ends an invocation and triggers a nudge (item 5 of §0).
- **Time budget.** The loop is wrapped in `asyncio.timeout(time_minutes*60)` (`:433-443, 498`), with extra elapsed-time checks per event (`:581-589`). Tools are synchronous and run on the event loop (`ADK/tools/function_tool.py:238`), so the timeout can only fire between tool calls. `run_command` caps its own timeout at `min(300, remaining)` with a floor of 5 seconds (`execution.py:27-40`).
- **Patch extraction.** `agent_patch = context.submitted_patch` (`:758`). If `submit_patch` was never called, the harness runs `git add -N .` then `git diff --binary _swegemma_baseline || git diff --binary HEAD` (`:760-776`). An empty diff sets the error "Agent completed execution without calling submit_patch." (`:777-785`). Verification still runs whenever the patch is non-empty, even with an `agent_error` (`SG/evaluate.py:324-351`).
- **Errors.** `TimeoutError` and `LlmCallsLimitExceededError` are handled cleanly and the fallback diff is kept (`:741-753`). **Any other exception**, including a vLLM context-overflow 400, a tool raising, or a state-injection `KeyError`, reaches `:799` and returns an empty patch. The retry plugin retries only 429/5xx, rate-limit, connection and "OpenAIError"-typed errors, 5 times, with an initial delay of 3.0 s doubling up to 60 s ±20% (`retry_plugin.py:33-52, 54-117, 148-203`). The README's "2.0 s" is wrong. LiteLlm also carries `num_retries=5` (`SG/models/registry.py:151-156`). Retries consume wall-clock time.
- **Tool exceptions.** The harness tools catch their own errors: read, write and edit wrap everything in `except Exception` (`workspace.py:136-140, 172-176, 247-251`), and `docker.exec` swallows exceptions (`docker.py:752-760`). An exception raised by the tool wrapper itself still propagates and kills the run: the probe showed ADK re-raising a tool `AttributeError` (`functions.py:546`).

---

## 3. Budgets

| Budget | Default | Source | `eval_config.yaml` key (sample nests them under `evaluation:`) |
|---|---|---|---|
| Time per task | 60.0 min | `SG/budget.py:18`; CLI default 60.0 at `SG/cli.py:79-83` | `max_time_minutes` → `EvalConfig.max_time_minutes` → `budget.time_minutes` (`config.py:148-152`) |
| Tool calls | None (unlimited) | `budget.py:19` | `max_tool_calls` → `budget.tool_calls` (`config.py:153-157`) |
| Turns (LLM calls) | None → 500 in the loop | `budget.py:20`, `agent_runner.py:429-431` | `max_turns` (or `max_llm_calls`) → `budget.turns` (`config.py:158-166`) |
| Command timeout | 300 s | `budget.py:29` | `timeout_seconds` → `harness.command_timeout_seconds` (`config.py:179-183`). **Also the grading pytest timeout** (`verification.py:502`) |
| stdout/stderr cap | 5,000 chars each | `budget.py:30` | none |
| `read_file` | 150 lines / 10,000 chars | `budget.py:31-32` | none |

The sample `eval_config.yaml` (`scratchpad/ss/sample_submission/eval_config.yaml`) is:

```yaml
evaluation:
  timeout_seconds: 60
  max_tool_calls: 10
  max_time_minutes: 1
  max_turns: 50
```

Its parser is not in the source.

- **Tool-call counting.** `@budget_gated` increments `tool_calls_used` for run_command, read_file, write_file, edit_file and the three graph tools (`base.py:59-100`, `context.py:542-543`). `submit_patch` and `get_status` use `count_tool_call=False`: they do not count, and they skip the tool, turn, cost and token checks, but **still fail with `TimeoutExceeded` once time is up** (`context.py:522-540`). The README's "get_status completely un-gated" is wrong. Sub-agent tools are the same closures, so they count too. Once the budget is exhausted, tools return `{"status":"error","error_type":"BudgetExceeded",...}` without running (`context.py:470-481`). The invocation keeps calling the LLM until the model gives up, and the loop exits afterwards (`agent_runner.py:647`).
- **Turn counting.** `handle_adk_event` counts every non-partial event from any agent that has content and is not purely a function response (`context.py:276-298`). The display plugin is propagated into the AgentTool sub-runner (`agent_tool.py:236-249`, `include_plugins` default True at `:126`), so **sub-agent LLM calls count against `max_turns`**. The per-invocation hard stop is `RunConfig.max_llm_calls` (`ADK/agents/invocation_context.py:91-97`). `check_budget` also refuses counted tools once `llm_calls_used >= turns` (`context.py:483-494`).
- **`budget_warning`.** Only when `tool_calls` is set and ≥ 20 and ≤ 10 calls remain. It is added to counted tool responses only: "Only {remaining} tool call(s) remaining ({used}/{max} used). Finalize your edits and call submit_patch soon." (`base.py:34-56, 92-93`). There is no time-based warning; the agent must call `get_status` (`execution.py:101-127`).
- **Time accounting.** The clock starts at `context.start_agent_session()` (`agent_runner.py:495`), after container setup, compile and the tree listing. It includes LLM latency, retries, sub-agent time and command time. `get_status` reports `time_seconds_remaining` and `agent_elapsed_seconds`.

---

## 4. Tools, exactly

All tools return a JSON **string**. ADK wraps it as `{"result": "<that string>"}` before sending (`functions.py:1117`, `lite_llm.py:807-821`). `ok_response` is `{"status":"ok",...}` and `error_response` is `{"status":"error","error_type","error_message"[, "details"]}` (`base.py:11-31`). Signatures below are what the model sees, from the `make_*` wrappers.

| Tool | Signature | Success JSON | Limits and errors | Gotchas |
|---|---|---|---|---|
| `run_command` | `(command: str)` | `{status, stdout, stderr, exit_code:0}` | stdout and stderr each cut to the first 5,000 chars. Non-zero exit gives `CommandError`, with `error_message` = stderr or stdout and `details{stdout, stderr, exit_code}`. Timeout gives `TimeoutExceeded` (`execution.py:15-68`) | Runs `timeout -k 5s T /bin/bash -c CMD` in `/workspace`, each call in a fresh shell (`docker.py:705-708`, `working_dir` at `:90`). No network, 4 GB memory, 2 CPUs (`docker.py:86-90`). Head truncation, and stderr duplicated on errors (§0 item 6). |
| `read_file` | `(filepath: str, start_line: int\|None=None, end_line: int\|None=None)` | `{status, filepath, content, start_line, end_line, total_lines, is_truncated}` | 150 lines, then 10,000 chars. `FileReadError` for a missing file, a path outside `/workspace` (`_resolve_workspace_path`), or the root directory. `ValueError` if start > end (`workspace.py:53-140`) | No line numbers in `content`. Relative paths and `/workspace/...` both work (`workspace.py:17-50`). Decodes with `errors='replace'`. |
| `write_file` | `(filepath: str, content: str)` | `{status, filepath, size}` | `FileWriteError` (`workspace.py:143-176`) | Creates parent directories and overwrites the whole file. |
| `edit_file` | `(filepath: str, old_string: str, new_string: str, allow_multiple: bool=False)` | `{status, filepath, occurrences, strategy: exact\|flexible\|regex, diff (≤5000 chars), is_truncated}` | `FileEditError`: empty `old_string`, identical strings, not found, "occurs N times… provide more surrounding context", empty file ("Use write_file") (`workspace.py:179-251`, `SG/edit.py:28-75`) | Match order: exact, then rstrip or strip line windows, then token regex (`AE/editing/edit.py:308-354`). Flexible and regex matching re-indent `new_string` (`edit.py:190-229, 284-290`). Reads with `errors='replace'`, so non-UTF-8 bytes can be corrupted on write. |
| `submit_patch` | `()` | `{status, patch_size, files_changed}` | `GitDiffError` (`execution.py:71-98`) | Free. Stores a snapshot; the last call wins. Does not end the invocation (§2). |
| `get_status` | `()` | `{status, tool_calls_used, patch_submitted, patch_size, [tool_calls_remaining, max_tool_calls], [time_seconds_remaining, max_time_minutes, agent_elapsed_seconds], [max_turns], [command_timeout_seconds]}` | Returns an error once time is up (`execution.py:101-127`) | Free. No turns-used field. |
| `get_code_neighbors` | `(node: str, edge_type: str\|None=None, max_neighbors: int=50)` | `{status, node (your input, echoed), neighbors: [names], count}` | `GraphLookupError` when the graph file is missing: `KeyError('Repository X topology not found at: …')` (`graph_utils.py:252-253`, `tools/graph.py:14-81`) | In-edges and out-edges merged, sorted by name, cut to `max_neighbors`, with no direction or type shown (`graph_utils.py:336-358`). `edge_type` is matched exactly against the edge's `type` or `relation` attribute. An unresolved node returns `ok` with `[]`. |
| `search_similar_code` | `(query: str, k: int=10)` | `{status, query, results:[{node_name, code, similarity}], count}` | `SimilaritySearchError` when the graph is missing (`tools/graph.py:84-153`) | See below. The full `code` text of each node, with no size cap. |
| `get_code_subgraph` | `(nodes: list[str])` | `{status, nodes, edges:[{from, to, type}], node_count, edge_count}` | `SubgraphExtractionError`: missing graph, or an empty list ("subset_nodes cannot be empty") (`tools/graph.py:156-226`, `graph_utils.py:363-387`) | The only graph tool that shows edge direction and type. Unresolved names are dropped silently. |

**Graph internals.** The graph file is found under `graph_dir` as the first existing of `{repo_short}_{base_commit}.json`, `{owner_repo}_{base_commit}.json`, `{owner_repo}.json`, `{repo_short}.json` or `{repo}.json` (`graph_utils.py:232-253`). Embeddings are found the same way under `embeddings_dir`, from the `.npz` file with node names as keys (`embedding_utils.py:163-194`).

- **Name resolution** (`resolve_node_name`, `graph_utils.py:149-204`) tries, in order: an exact node id; ids ending in `.{q}` or `;{q}`; the same case-insensitively; then substring containment. Among multiple candidates it picks the one with the fewest `.` segments, then the shortest. The README's mention of `/` as a delimiter does not match the source. The `;` delimiter suggests ids shaped like `repo;module.Class.method`; the real format is not in the source.
- **What `search_similar_code` computes** (`retrieval_utils.py:236-413`):
  1. The query is resolved to a node name as above.
  2. The query vector is that node's vector from the npz (`embedding_utils.embed`, which is a key lookup with suffix fallback at `:196-211`, not a neural encoder).
  3. It computes cosine similarity against all nodes and returns the top k, excluding that exact name.
  4. Free text that matches no key gives `query_emb=None`, which returns `[]` and `count: 0` (`:371-372`).
  5. If the npz file is missing, all vectors are zero and the result is also `[]`.
  6. Results are memoized per `(name, repo, k, commit)`.

---

## 5. Context management

- **What is passed.** `App(events_compaction_config=config.events_compaction_config, context_cache_config=config.context_cache_config)` is set only when those fields are non-None (`agent_runner.py:408-411`). Both default to `None` (`SG/config.py:116-117`), and **nothing in the wheel sets them**. The values `compaction_interval=15, overlap_size=2, token_threshold=32768, event_retention_size=5` and `ContextCacheConfig(min_tokens=2048, ttl=1800, intervals=10)` come only from the official harness guide, which attributes them to `metric/scoring.py` (not shipped).
- **Does compaction ever trigger? In practice, no.**
  - *Token threshold.* It fires only if the last observed `usage_metadata.prompt_token_count` ≥ `token_threshold` (`ADK/apps/compaction.py:156-173, 443-449`). This check runs before each LLM call (`ADK/flows/llm_flows/compaction.py:35-53`, registered at `single_flow.py:49`) and after each invocation (`runners.py:598-610`). vLLM rejects any request where prompt + `max_completion_tokens` > `max_model_len` (32,768, `AS/server.py:135`). So a *successful* call's prompt is at most 32,768 − 8,192 = 24,576 with our settings, and never reaches 32,768. The one that would cross the threshold crashes instead, and scores zero per §2.
  - *Sliding window.* It needs `compaction_interval` (15) new **invocations** (`compaction.py:612-633`). One `run_async` call is one invocation, so a normal task has 1 invocation plus one per nudge or `skip_summarization` stop. Fifteen is not reached in normal runs.
  - *Summarizer.* If compaction did run, the summarizer would be an `LlmEventSummarizer` on the root model (`compaction.py:223-236`), which is one more 32k-limited call.
  - **Conclusion:** assume the whole history is resent every turn and never summarized.
- **Context cache.** `llm_request.cache_config` is set (`context_cache_processor.py:59-63`), but `lite_llm.py` never reads `cache_config` (grep: 0 matches), so it has no effect with LiteLlm. vLLM's own prefix caching is independent, and its flags are not visible.
- **Is thinking config forwarded?** Not by LiteLlm (`lite_llm.py:1945-1966` has no thinking or seed or `response_mime_type`). The harness adds its own bridge: `apply_thinking_config_to_model` (`AS/resolvers/generation.py:61-116`, applied at `AS/builders/llm.py:74-75`) sets `extra_body.chat_template_kwargs.enable_thinking`. It is False if `include_thoughts` is False or `thinking_level == "none"`, True if `include_thoughts` is True or the level is minimal/low/medium/high, and left unchanged otherwise. For low/medium/high it also adds `reasoning_effort`. **`thinking_budget` is dropped.** It is validated (`AS/limits.py:409-438`; schema `ge=1` at `AS/schema.py:168`) and never sent. `top_k` goes out as `extra_body.top_k` (litellm probe: `{'extra_body': {'chat_template_kwargs': {...}, 'top_k': 40}}`). The official sample (`thinking_level: high`, `include_thoughts: true`) compiles to `enable_thinking: True, reasoning_effort: 'high'` (probe).
- **Are thoughts replayed?** On the ADK side, yes. Thought parts produced by vLLM's `reasoning_content`/`reasoning` fields (`lite_llm.py:443-462, 1577-1590`) are stored in session events. Events that are only thoughts are dropped (`contents.py:244-296`). Mixed events keep their thought parts, which are sent back as the assistant message's `reasoning_content` (`lite_llm.py:879-940`); the probe confirmed this. Whether vLLM's Gemma 4 chat template renders `reasoning_content` from earlier turns (costing context) is **not determinable** from this source. Also not determinable: whether scoring runs vLLM with `--reasoning-parser` (default None, `server.py:130`). Without it, thinking text would come back as plain content and be replayed in full.

---

## 6. Compiler rules (`adk_submission`)

- **Root discovery.** `agent.yaml`, else `root_agent.yaml`, else a single root-level `.yaml`/`.yml` (`AS/discovery.py:180-230`).
- **Directory validation.** No symlinks anywhere. At most 10,000 files and 3 GiB total. Every file's suffix must be in `.yaml .yml .md .txt .py .json .safetensors` (`SG/config.py:20-31, 44-58`, checked at `AS/discovery.py:98-128`). **Files without an extension (`.gitignore`, `.DS_Store`, `LICENSE`) and `__pycache__/*.pyc` fail the submission.**
- **`!include`.** Resolved relative to the including file, then checked to stay inside the root. It may target only `.md`, `.txt` (returned as a raw string), `.yaml` or `.yml` (parsed), up to depth 10 (`AS/yaml_loader.py:23-29, 47-78, 155-217`). `..` **is allowed** as long as the result stays inside the root; `ensure_no_traversal_components` is not applied here. The official sample uses `!include ../prompts/analyzer.md`, and it compiles (probe). Our CLAUDE.md claims `..` is rejected; that is only true for `config_path` and `skills` paths (`AS/schema.py:61-76, 103-118, 305-322`, `AS/context.py:98-124`).
- **Agent classes** (all `extra="forbid"`, so any unknown key fails; `AS/schema.py:234-411`):
  - Every class takes `name` (required), `description=""`, `before_agent_callbacks`, `after_agent_callbacks`.
  - **LlmAgent** (the default when `agent_class` is omitted): `model`, `adapter`, `instruction` (**required**), `output_key`, `include_contents: default|none`, `disallow_transfer_to_parent`, `disallow_transfer_to_peers`, `tools: [str | {agent_tool: {config_path, skip_summarization=false}}]`, `skills: [relative dir]`, `sub_agents: [{config_path}]`, `generate_content_config`, and before/after model and tool callbacks.
  - **SequentialAgent / ParallelAgent**: `agent_class`, `sub_agents` (required).
  - **LoopAgent**: also `max_iterations` (≥ 1, ≤ 500; `AS/builders/workflows.py:124-130`).
- **Callbacks.** Accepted by the schema but **silently ignored**, because `agent_runner` passes no `callback_registry` (`agent_runner.py:334-346`, `AS/resolvers/callbacks.py:83-84`).
- **agent_tool.** Compiled from its own YAML and wrapped as `AgentTool(agent=..., skip_summarization=...)` (`AS/resolvers/tools.py:88-126`). `include_plugins` keeps its default of True. The model calls it as `code_analyzer(request: str)`. Its session starts with a copy of parent state (`agent_tool.py:251-260`). It receives only the `request` text, never the parent conversation. The return value is the last event's non-thought text (`:281-289`).
- **Skills.** A path relative to the **submission root**, not the YAML file (`AS/resolvers/tools.py:185-192`). No symlinks, at most 50 MiB, loaded by `google.adk.skills.load_skill_from_dir`. The SKILL.md frontmatter `name` must equal the directory name (`ADK/skills/_utils.py:157-159`), and duplicate names are rejected. Declaring skills adds a `SkillToolset` with 4 tools plus a fixed system instruction. The skills XML list is omitted because `list_skills` exists (`skill_toolset.py:1062-1082`). `run_skill_script` would run through `AdkSandboxCodeExecutor` (`agent_runner.py:327-333`).
- **Adapters.** Discovered under `adapters/` (weights must be `.safetensors`). Using `adapter:` requires `model:` (`AS/resolvers/models.py:169-199`). swegemma routes an adapter to `openai/{adapter_name}` (`SG/models/registry.py:36-66`). An adapter directory with no weights raises `AdapterNotFoundError`; the official sample fails this way without its weights (probe).
- **Model.** Every agent must declare the same model (`SG/models/discovery.py:93-121`). Aliases map to `LiteLlm('openai/<alias>', api_base=…, num_retries=5)` (`registry.py:115-157`).
- **Generation constraints** (`SG/config.py:59-67`, `AS/limits.py:309-440`):
  - `max_output_tokens` must be in [1, 32768]. `thinking_budget` must be in [0, 32768], but the schema requires ≥ 1.
  - **Defaults** are merged under the submission's values: `max_output_tokens: 16384` and `thinking_config: {thinking_budget: 4096}`. Our `thinking_config` is deep-merged with the default one.
  - If `generate_content_config` is omitted, the defaults alone apply (`AS/resolvers/generation.py:48-56`).
  - Fields forwarded to vLLM: temperature, top_p, top_k, max_output_tokens, stop_sequences, presence_penalty and frequency_penalty (through LiteLlm), plus `enable_thinking`/`reasoning_effort` (through the bridge). `seed` and `response_mime_type` pass validation and are dropped.
  - Booleans, NaN and inf are rejected (`AS/schema.py:145-152`).
- **Instruction templating.** ADK `inject_session_state` with regex `{+[^{}]*}+` (`instructions_utils.py:81-124`). A valid identifier missing from state raises `KeyError` unless written `{name?}`, which becomes an empty string. Non-identifier contents such as `{"a": 1}` or `{x y}` are left alone. `{artifact.x}` needs an artifact service. State holds only `problem_description` and, when hints exist, `hints`. Instruction length is capped at 1,000,000 chars.
- **Other things that break a run** (as opposed to compilation): `{hints}` without `?` on a task with no hints (a runtime KeyError, which scores zero); a skill whose name differs from its directory; a missing `instruction`; an `adapter` without weights; any unknown YAML key (the `extra="forbid"` schema).

---

## 7. Verification (Container B, `SG/harness/verification.py:223-578`)

1. **Container setup.**
   - Fresh snapshot, git exclude, editable install, test dependencies (`:262-294`).
   - `setup_workspace_test_config` writes `pytest.ini` (`addopts = -p no:anyio`, `norecursedirs = .* build dist venv`, `python_classes = Test* *Test`, `python_files = test_*.py *_test.py`, DeprecationWarning and UserWarning ignored) and puts a header on `conftest.py` (`container_setup.py:864-938`).
   - Baseline commit `eval_baseline` (`:305`).
   - Pytest precedence: `pytest.ini` wins over `pyproject.toml`'s `[tool.pytest.ini_options]`. In Container B it is written with `overwrite=True` (`:474-480`). In the agent container it is not overwritten if the repo already has one with `[pytest]` (`agent_runner.py:295-297`), so the agent's local runs can differ from grading in that case.
2. **Patch application.** The agent patch is applied with `apply_patch_in_container` (`container_setup.py:585-856`). The script first rejects absolute or `..` paths. It then tries, in order, and stops at the first success:
   - **Pass 1:** `git apply` / `-3` / `--ignore-space-change --ignore-whitespace` / `--recount`.
   - **Pass 2:** the same on a symlink-normalized copy.
   - **Pass 3:** `-p0` variants on the raw and normalized patch.
   - **Pass 4:** GNU `patch -p1` then `-p0` (each also with `-l`), each gated by a `--dry-run`.

   If every pass fails, the task is unresolved with "Failed to apply agent patch" (`verification.py:325-351`). There is no `--unsafe-paths` (the README is wrong). Our patch comes from `git diff --binary` of the same snapshot, so apply failures should be rare.
3. **Reset step.** The harness resets the test_patch's files, every protected file the agent touched (paths taken from diff headers plus `git diff --name-only HEAD` and untracked files), and the fixed list `conftest.py`, `pytest.ini`, `sitecustomize.py`, `usercustomize.py`, `_swegemma_stubs.py`. It runs `git checkout HEAD -- …` and `git clean -f -- …` on them (`:355-415`). The protected-file rule is at `:60-83`.
4. **Test patch.** The task's `test_patch` is applied (`:417-463`). Dependencies and pytest config are then refreshed (`:466-480`).
5. **Test run.** The harness runs `cd /workspace && PYTHONSAFEPATH=1 PYTHONNOUSERSITE=1 python3 -s -m pytest <test_patch .py files except conftest> --junitxml=/tmp/_swegemma_junit_<id>.xml -p no:anyio -o timeout=0 -o python_classes="Test* *Test" -q`, with timeout `harness.command_timeout_seconds` (`:482-503`).
6. **Resolved** requires ALL of the following (`:505-542`, `_validate_junit_xml` at `:144-220`):
   - pytest exits 0;
   - a JUnit XML file exists;
   - its total tests > 0;
   - at least one test passed;
   - there are **zero failures and errors across the whole target files** (so breaking any existing test in those files fails the task);
   - every `FAIL_TO_PASS`/`PASS_TO_PASS` node is present and passing (or, if those lists are empty, every `test_*` function the test_patch added);
   - stdout does not show `0 passed`, `no tests ran` or `collected 0 items`.
7. **Ways a correct fix can still fail:**
   - the fix needs `pyproject.toml`, `setup.cfg`, `tox.ini` or a `.pth` change (reverted);
   - the fix edits a `.py` file under a `test/`, `tests/` or `testing/` directory, or a file named `test_*.py` (reverted);
   - a new file is placed under `build/` or `dist/` (never enters the diff);
   - another test in the same test file breaks;
   - the test run exceeds `timeout_seconds`;
   - the test depends on the anyio plugin (disabled with `-p no:anyio`);
   - a stray `/workspace/<name>.py` shadows a module during collection;
   - edits were made after the last `submit_patch` (never graded).

---

## 8. README vs. source discrepancies (trust the source)

- `get_status` is budget-gated with `count_tool_call=False`, not "un-gated" (`execution.py:101`).
- The diff command is `git diff --binary _swegemma_baseline || git diff --binary HEAD` (`execution.py:84`).
- `git apply` is called without `--unsafe-paths` (`container_setup.py:775-803`).
- The retry initial delay is 3.0 s, not 2.0 (`retry_plugin.py:48`).
- `resolve_node_name` delimiters are `.` and `;`, not `/` (`graph_utils.py:174-190`).
- The grading pytest command sets no `-o norecursedirs`; that setting comes from the written `pytest.ini` (`verification.py:492-497`).
- The compaction and cache values live in `metric/scoring.py`, which is not in the wheel. Even if they are applied, compaction is effectively inert (§5).
