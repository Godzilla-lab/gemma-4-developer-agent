# Submission log

One Kaggle submission per day. Every zip is compiled with the official
compiler (`scripts/compile_with_harness.py`) before it is handed over.
Kaggle requires the upload to be named `submission.zip`; `make anchor` / `make package`
write `dist/anchor/submission.zip` and `dist/full/submission.zip`.
Public LB uses ~60 tasks (~0.017 per task), so differences under ~0.03 are noise.

| # | Date | Zip | sha256 (12) | Commit | What changed | Public LB |
|---|---|---|---|---|---|---|
| 1 | 2026-09-24 | anchor.zip (v2) | 1d584c9f1705 | 96542a5 | Single agent, LB#1 sampling (T 0.2, top_k 40, 8192 out, thinking off), research-based prompt, no eval_config | pending |
| 2 | 2026-09-24 | submission.zip (v3 anchor) | 5c78da5bc5c5 | 52a1468 | + eval_config (35 tool calls, 45 turns), harness/paper-backed prompt rules | **Error: Notebook Exceeded Allowed Compute** |
| 3 | next | submission.zip (v3.1 anchor) | 813adeccab43 | see git log | v3 + `max_time_minutes: 4` (host: tasks run sequentially, 12 h overrun errors the run) + `timeout 120` on every python/pytest command, no servers/background jobs (agent commands share the model's machine with no resource limits) | — |

## Notes on errors
- v3 error, likely causes: (1) no per-task time cap. The host said hidden tasks run one after another and a 12 h overrun errors the run. (2) The Kaggle sandbox is `subprocess`, with no memory, disk or process limits (`swegemma/sandbox/subprocess.py`), so a runaway agent command can take the notebook down. v3.1 guards against both. If v3.1 also errors, submit the unmodified official sample next to check the pipeline.

## Candidate experiments (one variable at a time)
- Thinking on (`include_thoughts: true`) vs off.
- Temperature 1.0 / top_k 64 (Gemma default) vs 0.2 / 40.
- Full submission.zip (analyzer sub-agent + skill) vs anchor.
- Keyword-to-entity search skill script (LocAgent / AutoCodeRover style).
