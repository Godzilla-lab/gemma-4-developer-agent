# Harness facts that shape our design

Condensed from the official harness guide (competition data, not included here). Section numbers refer to that file.

## Submission rules (§2)
- Exactly one root config: `agent.yaml` (or `agent.yml`, `root_agent.yaml`, `root_agent.yml`).
- `!include` resolves **relative to the including file**. `..`, absolute paths and symlinks are rejected, so a file in `sub_agents/` cannot include `prompts/`. Our sub-agent keeps its prompt in `sub_agents/prompts/`.
- Allowed extensions: `.yaml .yml .md .txt .py .json .safetensors`. Anything else fails validation.
- `generate_content_config` may not set `tools`, `system_instruction`, `http_options`, `safety_settings` or `response_schema`. `max_output_tokens` and `thinking_budget` are ≤ 32768.
- Total unpacked size < 3 GiB.

## Instruction templating (§5.1)
ADK replaces `{name}` in instructions from session state and raises an error if the key is missing. The harness sets `problem_description` always, and `hints` **only when non-empty**, so write `{hints?}`. Avoid any other `{identifier}` in prompts. `scripts/validate_submission.py` checks this.

## What the agent already receives (§5.2)
The first user message already contains the problem statement, hints, budget, environment rules and a `find . -maxdepth 3` listing. The system prompt should cover method, not repeat the task.

## Loop and termination (§5.3)
- The session ends right after the turn in which `submit_patch()` is called.
- A turn that ends without a tool call triggers a nudge. More than 3 nudges in a row ends the session.
- A thought that runs past `max_output_tokens` cuts off the tool call. Keep reasoning short and edits small.

## Tools (§6)
- `read_file`: at most 150 lines and 10,000 chars per call.
- `run_command`: 300 s timeout, output cut at 5,000 chars.
- `edit_file`: tries an exact match, then a whitespace-flexible one, then a regex one. Errors if `old_string` is not unique.
- `search_similar_code` takes **symbol names**, not sentences. There is no live embedding model; it looks up the query among node names.
- `submit_patch` and `get_status` don't count against the tool-call budget.

## Grading (§8)
- Patch = `git add -N . && git diff HEAD`. Untracked files in `/workspace` end up in the patch; scratch files belong in `/tmp`.
- Test files named in `test_patch` are reset before grading, so edits to them are thrown away.
- Pass means pytest exits 0 on the target tests.
- A patch is extracted even if the agent never calls `submit_patch`. A partial fix still gets graded.

## Budget math
12 h across about 120 hidden tasks (§ competition overview) is roughly **6 minutes per task** if tasks run one at a time. Concurrency on the scoring machine is not documented. The default per-task limit is 60 minutes (`SWE_MAX_TIME_MINUTES`), so a slow agent could run out of total time before reaching every task. Set a per-task limit in `eval_config.yaml` once the sample submission shows its schema.

## Hardware (§3, §4.1)
- vLLM on 4× L4 with 32k context. ADK compacts context every 15 events.
- Each sandbox container gets 4 GiB RAM and 2 vCPUs, and has no network.
