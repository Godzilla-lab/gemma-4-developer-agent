# Google – The Gemma 4 Developer Agent Competition

Kaggle: https://www.kaggle.com/competitions/gemma-4-developer-agent
Paper track: https://www.kaggle.com/competitions/gemma-4-developer-agent-paper

## Goal
Post-train Gemma 4 into an autonomous software-engineering agent that navigates a Python repository offline and drafts a patch for a real bug report or feature request.

## What you submit
`submission.zip` with `agent.yaml` at the archive root: a declarative Google ADK agent config (prompts, sub-agents, skills, optional LoRA adapters). No Python entrypoints. Full contract: the official harness guide (competition data, not included here) and [harness_notes.md](harness_notes.md).

## Scoring
SWE-bench style pass/fail. For each task, the agent's patch is applied to the repo, the task's hidden tests are added, and pytest runs. Score = percentage of tasks whose tests pass.
- About 120 test tasks from **private** repositories, split evenly between public and private leaderboards.
- The agent has **12 hours for all tasks**, including sandbox setup but excluding validation. Per-task time limits can be set in `eval_config.yaml`.
- Test tasks were checked so a larger frontier model passes, or comes within one test case of passing.

## Model and hardware
- Model: only `gemma-4-31b-it-qat-w4a16-ct`, for every agent and sub-agent.
- Up to 8 LoRA adapters (rank ≤ 128, `.safetensors`), total submission < 3 GiB. Different agents may use different adapters.
- Serving: vLLM on 4× NVIDIA L4 (96 GB), `max_model_len = 32768`.

## Tools the agent can call
`run_command`, `submit_patch`, `get_status`, `read_file`, `edit_file`, `write_file`, `get_code_neighbors`, `search_similar_code`, `get_code_subgraph`, plus sub-agents via `agent_tool` and skills via `run_skill_script` / `load_skill_resource`.

## Data (22.4 GB, Apache 2.0)
| Path | Contents |
| --- | --- |
| `tasks.jsonl` | 129 public dev tasks: `instance_id`, `repo`, `base_commit`, `problem_statement`, `hints_text`, `patch`, `test_patch`, `created_at` |
| `snapshots/` | 129 `.tgz` git repos frozen at `base_commit` (21.5 GB) |
| `graphs/` | NetworkX call/dependency graphs (JSON) behind the graph tools |
| `embeddings/` | 256-dim node embeddings (`.npz`) behind `search_similar_code` |
| `wheels/` | 124 offline wheels mounted at `/wheels` |
| `docker/`, `sandbox/setup.py` | Sandbox image specs and setup script |
| `sample_submission/` | Baseline ADK submission |
| the official harness guide | Harness guide (part of the competition data; not redistributed here) |

Public tasks come from fastapi/fastapi, Textualize/rich, psf/requests and encode/httpx.

## Timeline (23:59 UTC)
| Date | Event |
| --- | --- |
| 2026-09-23 | Start |
| 2026-11-12 | Paper track deadline (optional) |
| 2026-11-25 | Entry and team merger deadline (accept the rules before this) |
| 2026-12-02 | Final submission deadline |

## Prizes ($100,000)
- Leaderboard: $37,000 / $18,000 / $10,000.
- Paper award: $35,000 for original research (PEFT/RL for SWE agents, code graphs and embeddings, new benchmarks, LLM graph reasoning).
