# Gemma 4 Developer Agent — 50 Kaggle submissions, documented

Our full entry for [Google – The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent)
on Kaggle (September to December 2026), by team **Godzilla1215**.

The task was to turn `gemma-4-31b-it-qat-w4a16-ct` into an offline coding agent that fixes real GitHub issues in
Python repositories. A run scores the share of hidden tasks whose tests pass after the agent's patch.

We did not win. This repo publishes everything we tried, including what failed, in the hope that it saves someone else
a few weeks:

- **every submission**, with its config, its public and private score, and the one change it made;
- **the analysis behind each change** in [`docs/experiments.md`](docs/experiments.md) and [`docs/playbook.md`](docs/playbook.md);
- **failure breakdowns** from our own local runs (why the agent missed a task, bucket by bucket);
- **the tooling**: an offline validator for the submission format, a packager, and trajectory analysis scripts.

---

## Results at a glance

| | |
|---|---|
| Submissions | 50 over 70 days (limit: 1 per day, only 1 scoring at a time, each run 15-45 h to score) |
| Best public score | **0.20** (`public024_tail`, `public024_vis`): about 12 of 58 tasks |
| Best private score | **0.17**, reached by six different bundles |
| Public vs private correlation | **0.55** over 45 scored submissions |
| Errors | 5 runs exceeded Kaggle's 12-hour limit and scored nothing |

All scores are in [`docs/submissions.csv`](docs/submissions.csv), and every bundle is indexed in
[`bundles/README.md`](bundles/README.md).

Mean score by family, public vs private:

| Family | Runs | Public mean | Private mean |
|---|---|---|---|
| Phase 1: public baseline + our changes (`top15*`) | 14 | 0.110 | 0.084 |
| Phase 1: behaviour-rule variants (`rules*`) | 5 | 0.122 | 0.130 |
| Phase 2: flexonafft at 7 minutes (`flexonafft_7min*`) | 8 | 0.147 | **0.147** |
| Phase 3: public 0.24 bundle variants (`public024*`, excluding tail/vis) | 9 | 0.149 | 0.131 |
| Phase 3: `public024_vis*` | 5 | **0.176** | 0.126 |
| Phase 3: `public024_tail*` | 3 | 0.167 | 0.113 |

## What we learned

**1. The leaderboard was mostly noise, and we optimized for it anyway.** With about 58 public tasks, one task is
0.017. Identical runs move by ±2 tasks. Our "best" bundles (tail and vis, 0.20 public) were the top public family
but fell to 0.113-0.126 on the private set. The plain 7-minute flexonafft family was the most stable (0.147 on
both). The same zip submitted twice got the same public score but different private scores (0.15 vs 0.08), so
single runs cannot separate changes smaller than about 3 tasks. If we did it again, we would pick final submissions by
the mean of a whole family across many runs, never by one high score.

**2. Time, not intelligence, was the binding constraint.** Without a time cap, this model solves 36-50% of public tasks
(forum reports). Within Kaggle's 12-hour budget it gets about 8 minutes, roughly 17,000 output tokens, per task, and a
third of runs hit the cap. Anything that added turns or time either did nothing or blew the 12-hour limit; we lost five
submissions that way.

**3. Thinking on was the single largest real gain.** Turning on the coder's thinking moved the baseline from about 0.09
to 0.12-0.13 on both public and private, and it held across reruns.

**4. Prompt rules almost never helped.** We tried about 15-20 extra instructions: read the tests first, edit by call N,
clean up with git status, run the whole test file, compile-check edits, and others. On public, none beat its parent by
more than noise, and most lost 1-3 tasks. The model already follows the obvious advice; the bottleneck is tokens.

**5. Know your harness.** Reading the harness wheel source surfaced facts that matter more than any prompt tweak:
- each command's output is cut to its **first** 5,000 characters, so pytest's summary is lost unless you pipe through `tail`;
- context compaction drops tool results and keeps only reasoning text;
- `prompt + max_output_tokens > 32,768` makes vLLM reject the request, which scores 0 even after a good edit;
- a file without an extension (`LICENSE`, `.gitignore`) inside the bundle fails validation.

Our condensed notes are in [`docs/harness_notes.md`](docs/harness_notes.md) and
[`research/05_official_harness.md`](research/05_official_harness.md).

**6. Local benchmarks did not predict Kaggle.** Our best local run (18/61 tasks) scored 0.10 on Kaggle, below the bundle it was
meant to beat (0.17). The local task mix, hardware speed and timeouts were all different enough to matter.

## How the agent works

A submission is a declarative [Google ADK](https://google.github.io/adk-docs/) agent: YAML and Markdown only, with no
Python entry point. The organizers compile it and run it in a sandbox against each hidden task.

```
bundles/public024_vis/
  agent.yaml            # one agent, the competition model, the harness tools
  configs/sampling.yaml # temperature 0.2, top_p 0.95, 8192 output tokens, thinking 4096
  eval_config.yaml      # 8 minutes, 28 tool calls, 80 turns, 240 s command timeout per task
  prompts/system.md     # limits, call plan, locate → edit → verify → submit procedure
```

The final prompt tells the model:
- its hard limits;
- a call plan (locate in calls 1-8, edit by call 12, verify, then stop exploring at call 20);
- how to keep every command's output under the harness cut (`| head -n 30` on searches, `2>&1 | tail -n 40` on tests);
- to apply a change to every parallel implementation (sync/async, multiple backends);
- to always leave a non-empty source patch, since an unedited tree scores zero.

## Repository layout

```
bundles/        every submitted agent (45 bundles), indexed with scores in bundles/README.md
submission/     the original multi-agent design (coder + read-only analyzer sub-agent + bug-fix skill)
variants/       the first single-agent "anchor" variants (Sept 24-30); package with --variant <name>
docs/
  experiments.md          submission log: date, sha, what changed, score, interpretation (55 rows)
  playbook.md             what worked, what failed, and why; the plan for each round
  what_moves_the_score.md the evidence on which levers matter
  submissions.csv         public + private scores of the last 50 submissions
  failure_analysis_*.md   per-task failure buckets from local runs
  harness_notes.md        the harness facts that shape the design
research/       background research: agent scaffolds, SWE-bench papers, training options, public notebooks
scripts/        validate_submission.py, package_submission.py, failure_analysis.py, task_stats.py,
                train_lora.py / build_sft.py (LoRA experiments), kaggle_run.py (REST submit helper)
kaggle_cells/   notebook cells we used for local A/B runs on Kaggle GPUs
tests/          pytest for the scripts and for the real submission
```

## Reproduce

```bash
pip install -r requirements-dev.txt
python3 -m pytest -q                                   # tests, including validation of submission/
python3 scripts/validate_submission.py bundles/public024_vis
python3 scripts/package_submission.py --src bundles/public024_vis --out dist/public024_vis/submission.zip
```

Upload `submission.zip` on the competition's *Submit Prediction* page. To analyse local runs, download the competition
data into `data/` (it is git-ignored and must not be redistributed) and see `scripts/task_stats.py` and
`scripts/failure_analysis.py`.

## Credits

Our best bundles are built on public Kaggle notebooks shared under Apache 2.0. Thank you to their authors:
- **romanrozen / kozykappa**: the 0.12-0.15 analyzer + coder bundle (Phase 1 base, `bundles/top15`);
- **flexonafft**: the budget-aware 0.22 bundle (Phase 2 base, `research/pub/flexonafft_022.txt`);
- **honghanhhh**: the 0.24 bundle (Phase 3 base, `bundles/public024`);
- **gluzdov**: the 0.18 notebook we studied (`research/pub/gluzdov_018.txt`).

Thanks also to the many competitors who shared measurements on the competition forum: noise studies, the harness
output cut, context compaction behaviour, and edit-tool failure rates. Forum thread numbers are cited inline throughout
`docs/` and `research/`. And thanks to Google and Kaggle for running the competition and the compute behind it.

The official harness guide, sample submission and task data belong to the competition and are **not** included here.

## License

Our code and docs are released under the [Apache License 2.0](LICENSE). Bundles derived from the public notebooks above
keep their original Apache 2.0 terms.
