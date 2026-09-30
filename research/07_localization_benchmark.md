# 07: Offline localization benchmark for `code_search.py`

Date: 2026-09-30. Script: `scripts/localization_benchmark.py`. Tool under test:
`submission/skills/python-bugfix/scripts/code_search.py`.

## Headline

On all 129 tasks in `data/tasks.jsonl` (128 with a gold file that exists at the base commit):

| repo | tasks | localizable | Hit@1 cs order | Hit@5 cs order | **Hit@1 cs vote** | **Hit@5 cs vote** | Hit@1 grep -rl | Hit@5 grep -rl | gold func in `find` | find p50/max s | grep p50/max s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi/fastapi | 67 | 66 | 9/66 (14%) | 35/66 (53%) | 21/66 (32%) | 46/66 (70%) | 20/66 (30%) | 46/66 (70%) | 29/65 (45%) | 0.23/0.66 | 0.23/0.43 |
| psf/requests | 13 | 13 | 10/13 (77%) | 12/13 (92%) | 11/13 (85%) | 12/13 (92%) | 8/13 (62%) | 11/13 (85%) | 11/12 (92%) | 0.10/0.13 | 0.04/0.06 |
| Textualize/rich | 48 | 48 | 18/48 (38%) | 29/48 (60%) | 22/48 (46%) | 29/48 (60%) | 13/48 (27%) | 21/48 (44%) | 18/45 (40%) | 0.12/0.35 | 0.08/0.16 |
| encode/httpx | 1 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0.11/0.11 | 0.04/0.05 |
| **ALL** | 129 | 128 | 38/128 (30%) | 77/128 (60%) | **55/128 (43%)** | **88/128 (69%)** | 42/128 (33%) | 79/128 (62%) | 59/123 (48%) | 0.17/0.66 | 0.18/0.43 |

- Largest single `code_search.py` output across all 664 calls: 3,497 chars, under the 3,500 cap.
- Every call exited 0. The benchmark asserts this.
- The slowest call was 0.66 s, a cold index of fastapi (1,166 .py files) right after a checkout. A warm `find` on fastapi takes about 0.06 s.
- Plain `grep -rl` costs about 0.007 s per identifier.

What this means:
- With vote ranking over its output, code_search beats plain `grep -rlF` over the same identifiers: +10 points Hit@1 and +7 points Hit@5 overall.
  - The biggest gain is on rich (Hit@1 +19, Hit@5 +16).
  - It ties on fastapi.
- In "order of appearance" ranking, code_search is worse at Hit@1 (30% vs 33%). On fastapi it drops to 14%.
  - The top file is whichever file defines the *first* extracted identifier. Generic words often come first, and their substring matches pick an unrelated file.
  - A model that reads the output top to bottom is exposed to the same trap.
  - Takeaway for the prompt: tell the model to prefer files that show up for several identifiers, and to pass specific identifiers (CamelCase, snake_case, dotted names) rather than plain words.
- For comparison, the #1 public notebook's TF-IDF baseline (cited in `00_SYNTHESIS.md`) scores Hit@1 34% and Hit@5 48%. That number comes from a different retrieval set-up, so treat it as context only, not as a head-to-head result.

## Method (exact)

### Source code
- `git clone` from GitHub worked through the proxy, so no sdist fallback was needed.
- Repos: `Textualize/rich`, `fastapi/fastapi`, `psf/requests` and `encode/httpx`, cloned into the session scratchpad `repos/`.
- For each task: `git checkout -q --force <base_commit>`, then `git clean -qfdx`.
- All 129 base commits checked out successfully.

### Gold
- **Gold files:** every `+++ b/<path>` in `patch` that ends in `.py` and is not a test path.
  - Test paths match `(^|/)(tests?|testing)/`, `test_*.py`, `*_test.py` or `conftest.py`.
- **Localizable:** at least one gold file exists at the base commit. One task (`fastapi_15661`) only adds a new file, so it is excluded from the Hit@k denominators.
- Many fastapi gold patches also touch `docs_src/*.py`. Those count as gold files; see the caveats below.
- **Gold functions:** names in `@@ ... def|class NAME` hunk headers, plus `def NAME` on any context, `+` or `-` line of a non-test .py file. This includes functions the patch *adds*, which `find` cannot find at the base commit, so the 48% is a lower bound.

### Identifier extraction
Deterministic, in `extract_identifiers()`, at most 12 identifiers per task, in priority order:
1. Strip HTML comments (the fastapi PR template is mostly comments) and traceback frame lines.
2. Tokens inside backticks, split on whitespace, `=` and `,`, then trimmed of `()[]{}<>:;,.!?"'@*#` and any trailing `(...)`.
3. Dotted names `a.b.c`, with URLs removed first.
4. CamelCase words.
5. snake_case words.
6. Quoted identifier-like strings.
7. A fallback of up to 6 lowercase words of 5+ letters that are not stopwords.

After collection:
- Deduplicate case-insensitively.
- Drop stopwords (a ~250-word list that includes the repo names and common HTTP and terminal vocabulary), tokens shorter than 3 chars, and pure numbers.
- Only 2 tasks yield no identifier.

### code_search runs (with `CODE_SEARCH_ROOT=<clone>`)
- One `find ID1 ID2 ...` call with every identifier.
- One `grep ID` call for each of the first 5 identifiers.
- Paths are parsed from the output: the `path:line  kind` lines of `find` and the `  N  path.py` count lines of `grep`.

Two ways to rank the files:
- **order:** the order of first appearance, `find` output first, then each `grep` output in turn.
- **vote:** a file scores one point per distinct identifier whose `find` section or `grep` output lists it. Ties break by order of first appearance.

**Gold func in `find`:** any gold function name appears as a word in the `find` output. The denominator is the tasks with at least one gold function.

### Baseline
- For each identifier: `grep -rlF --include=*.py --exclude-dir={.git,tests,test,testing} -- ID .`, then drop test paths.
- Files are ranked by the number of identifiers they match. Ties break by first appearance.
- It uses the same identifiers and the same gold set as code_search.

### Timing
- Wall-clock time per `code_search.py` subprocess, including Python start-up and the index build.
- The cache file is `/tmp/.code_search_index.json`. Every checkout changes mtimes, so the first call after a checkout re-parses the changed files.

### To reproduce
```bash
python3 scripts/localization_benchmark.py --repos <dir with rich/ fastapi/ requests/ httpx/> --json out.json
```
The full run takes about 6 minutes.

## Error analysis (fastapi, order ranking)
In 13 fastapi tasks, grep beats order ranking at Hit@1. Typical causes:
- **A generic first identifier.** Examples: `OpenAPI` (a substring match in `openapi/models.py`) came before `root_path`, and `anyOf`/`content` hit `scripts/*.py`.
  - Vote ranking fixes most of these, because the gold file matches several identifiers.
- **A definition file vs. a use file.** `find Depends` points at `param_functions.py` and `params.py`, while the fix lives in `dependencies/utils.py`, which *uses* `Depends`.
  - That is what `refs` is for. The benchmark does not call `refs`.
- **Docs-only gold.** For example, `docs_src/metadata/tutorial001_1_py39.py` is ranked low on purpose, because code_search ranks `docs_src/` after library code.

## Caveats
- The benchmark runs extraction offline. The agent (Gemma) chooses its own identifiers, and often better ones, such as names from a traceback. These numbers measure the tool with a crude query generator, not the agent.
- fastapi problem statements are PR descriptions, and 10 of 67 are under 200 chars. Several gold files are `docs_src/` examples, which no identifier search can reasonably rank first.
- The public tasks come from 4 repos. The hidden set uses different repos "built the same way".

## Is the script safe to ship?
- **Output size:** hard cap enforced in `emit()`, which stops at 3,460 chars and appends a truncation note.
  - Max observed 3,497 chars over 664 benchmark calls, well under the `run_command` 5,000-char cut.
  - Signatures are compacted: `Annotated[X, Doc(...)]` becomes `X`, defaults become `=...`, each annotation is capped at 40 chars and each signature at 160.
  - Without that compaction, one fastapi signature was more than 3 KB.
- **Exit codes:** always 0.
  - Unknown commands, missing arguments, a missing root, a corrupt cache, a read-only cache directory, non-UTF-8 and Python 2 files, and empty or one-character names all print a message.
  - Any exception inside a command is caught and printed as `code_search error: ...`.
  - Nothing is written to stderr.
- **Runtime:** a cold fastapi index takes under 0.7 s and a warm one under 0.1 s, against a 300 s tool timeout.
  - The cache JSON for fastapi is about 0.8 MB in `/tmp`, outside `/workspace`, so it never lands in the patch.
- **Residual risks:**
  - A Python 2 or syntax-error file is silently absent from `find`, `show`, `outline` and `refs`. It still appears in `grep`.
  - `refs` re-reads and re-parses every file that contains the name, so it is not cached: about 0.3 s on fastapi.
  - The cache is keyed only by root and mtime, so two different trees mounted at the same `/workspace` path with identical mtimes would reuse stale entries. That is unlikely in one sandbox.
  - The in-sandbox interpreter must support `ast.unparse` (Python 3.9+). On 3.8 the signatures fall back to `...`.
