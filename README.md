# Gemma 4 Developer Agent

Entry for [Google – The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) on Kaggle: turn `gemma-4-31b-it-qat-w4a16-ct` into an offline agent that fixes real Python issues. The score is the share of hidden tasks whose tests pass after the agent's patch.

> **Keep this repo private until the competition ends (Dec 2, 2026).** The rules forbid sharing code privately outside the team, and the competition data may not be redistributed. Never commit anything from `data/`.

## Layout

```
submission/                  # exactly what gets zipped and uploaded
  agent.yaml                 # root agent: swe_coder
  configs/sampling.yaml      # generation settings (!include)
  prompts/system.md          # swe_coder's instructions
  sub_agents/code_analyzer.yaml       # read-only navigator, used as an agent_tool
  sub_agents/prompts/code_analyzer.md
  skills/python-bugfix/      # SKILL.md + per-repo notes in resources/
scripts/
  validate_submission.py     # offline copy of the harness's submission checks
  package_submission.py      # validate, then build dist/full/submission.zip
  task_stats.py              # stats over tasks.jsonl to guide prompt tuning
variants/anchor/agent.yaml   # single-agent root config, packed with the same prompt
tests/                       # pytest for the scripts and the real submission
docs/                        # competition summary, harness notes, official HARNESS_README
data/                        # competition data goes here (git-ignored)
```

## What the public tasks look like (`make stats`)

- 129 tasks: fastapi 67, rich 48, requests 13, httpx 1. The hidden set uses private repos built the same way.
- Problem statements are **pull-request titles and descriptions**, not bug reports. Rich ones are tiny (median 139 chars, for example "fix fonts"). 24 contain PR-template checklists. None have hints.
- 91/129 fixes touch a single file. The median fix changes 12 lines. No fix edits tests or adds files.
- 15 fastapi fixes edit `docs_src/` example apps, which tests import.

## Agent design (baseline)

- **`swe_coder`** (root) has all 9 harness tools. It follows a fixed routine: understand, locate, reproduce in `/tmp`, fix with small edits, verify with targeted tests, clean up, `submit_patch`.
- **`code_analyzer`** is a read-only sub-agent. It answers broad "where/why" questions and returns a short report. Because it runs as an `agent_tool` with `skip_summarization: true`, its file reads stay out of the coder's 32k-token context.
- **`python-bugfix`** skill: layout notes for fastapi, rich, requests and httpx, plus general rules for unseen repos (the hidden test set uses private repositories).
- Sampling: temperature 0.3, 16k output tokens, 4k thinking budget. That budget keeps tool calls from being cut off, as the harness README recommends.
- No LoRA adapters yet.

## Quickstart

```bash
make install     # pyyaml + pytest
make test        # 29 tests, including validation of the real submission/
make validate    # check submission/ against the harness rules
make package     # -> dist/full/submission.zip (full agent: sub-agent + skill)
make anchor      # -> dist/anchor/submission.zip (single agent, same prompt; lowest load risk)
```

Submit `anchor.zip` first to get a safe score on the board, then submit `submission.zip` as the challenger.

Upload `dist/full/submission.zip` on the competition's **Submit Prediction** page. The limit is **1 submission per day**, and you can pick 2 final submissions.

### Task statistics
Download `tasks.jsonl` from the competition Data tab into `data/`, then:
```bash
make stats
python3 scripts/task_stats.py --show fastapi_11194   # one task in full
```

### Local evaluation (needs a GPU box with Docker)
The official harness command, from `docs/HARNESS_README.md` §9. It needs the full dataset (snapshots, graphs, embeddings, wheels) and the `swegemma` package:
```bash
swegemma eval \
  --tasks data/tasks.jsonl --snapshots-dir data/snapshots \
  --submission-dir submission --results-dir results/run_01 \
  --sandbox docker --max-time-minutes 10 --concurrency 2 \
  --task-ids fastapi_11194 rich_3454 requests_7205
```

## Roadmap

1. **Baseline on the leaderboard.** Match `submission/` to the official `sample_submission/` (pending download), then submit.
2. **Tune prompts and skills** using `task_stats.py` and traces from local eval runs. Set a per-task time limit in `eval_config.yaml`: 12 h across about 120 tasks is roughly 6 minutes per task if they run one at a time.
3. **LoRA SFT** on successful agent trajectories. Stay within rank ≤ 128 and < 3 GiB total. Check the forum thread on distillation from external LLMs before using a stronger model's trajectories.
4. **RL** against the pass/fail signal.
5. **Paper track** writeup (optional, due Nov 12).

## Key dates (23:59 UTC)
Entry and team merger deadline: Nov 25 · Final submission: Dec 2, 2026. See [docs/competition.md](docs/competition.md).
