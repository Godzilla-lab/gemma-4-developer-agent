# Gemma 4 Developer Agent — notes for Claude

Kaggle competition entry. `submission/` is a declarative Google ADK agent (YAML + Markdown only) that the organizers compile and run against hidden Python bug-fix tasks. Read `docs/harness_notes.md` before changing anything in `submission/`; the full spec is `docs/HARNESS_README.md`.

## Commands
```bash
python3 -m pytest -q                              # must pass before every commit
python3 scripts/validate_submission.py submission
python3 scripts/package_submission.py             # -> dist/full/submission.zip
python3 scripts/task_stats.py --tasks data/tasks.jsonl
```

## Rules that bite
- One model everywhere: `gemma-4-31b-it-qat-w4a16-ct`.
- `!include` resolves relative to the including file; `..` is fine while it stays inside the submission (only `config_path` and `skills` paths reject `..`).
- Files without an extension (`.gitignore`, `.DS_Store`) fail validation; the packager skips junk and only packs referenced files plus `eval_config.yaml`.
- Skills: ADK only loads `references/`, `assets/`, `scripts/` inside a skill; the skill name must equal its directory name.
- A context overflow scores 0 even after `submit_patch` (unhandled error in swegemma's agent_runner); running out of turns keeps the diff. See `research/05_official_harness.md`.
- Before handing over a zip, compile it with the official compiler: `.harnessenv/bin/python scripts/compile_with_harness.py dist/<zip>`.
- No `{identifier}` in prompts except `{problem_description}` and `{hints?}`. ADK treats braces as state variables and crashes on missing keys.
- Only `.yaml .yml .md .txt .py .json .safetensors` inside `submission/`.
- Never commit `data/` or anything downloaded from the competition except `docs/HARNESS_README.md`. Keep the repo private: the rules ban private code sharing and redistributing the data.
- The limit is 1 Kaggle submission per day, so validate and package locally first.
