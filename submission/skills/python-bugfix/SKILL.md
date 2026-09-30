---
name: python-bugfix
description: Repository-specific notes for fixing issues in fastapi/starlette/pydantic, rich, requests/urllib3 and httpx/httpcore style Python codebases. Load the resource that matches the repository you are working on.
---

# Python bug-fix notes

Load the resource for the current repository with `load_skill_resource`:

| Repository | Resource |
| --- | --- |
| fastapi/fastapi (also starlette, pydantic) | `references/fastapi.md` |
| Textualize/rich | `references/rich.md` |
| psf/requests (also urllib3) | `references/requests.md` |
| encode/httpx (also httpcore) | `references/httpx.md` |
| anything else | `references/general.md` |

The hidden test set comes from different, private repositories built the same way, so `references/general.md` applies everywhere.

# Search commands

`scripts/code_search.py` searches `/workspace` with the Python `ast` (functions, classes, methods, async defs). Output is capped at 3,500 chars, tests are skipped unless `--tests` is passed, and a miss prints the closest names instead of failing. Prefer it over `grep` and the graph tools when locating code.

| Command | What you get |
| --- | --- |
| `find NAME [NAME ...]` | `path:line  kind  Qualified.name(signature)` for each definition |
| `outline PATH` | file skeleton: classes, defs, module assignments with line numbers |
| `show NAME [--max-lines 80]` | body of the best match with line numbers |
| `refs NAME` | call sites and import lines with the enclosing function (cap 40) |
| `grep TERM` | files with match counts, then the first 20 `path:line` hits |

Examples of the exact harness call:

```
run_skill_script(skill_name="python-bugfix", file_path="scripts/code_search.py", args=["find", "APIRouter.add_api_route", "jsonable_encoder"])
run_skill_script(skill_name="python-bugfix", file_path="scripts/code_search.py", args=["show", "solve_dependencies", "--max-lines", "60"])
run_skill_script(skill_name="python-bugfix", file_path="scripts/code_search.py", args=["refs", "Segment.split_cells"])
```
