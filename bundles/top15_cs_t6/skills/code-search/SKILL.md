---
name: code-search
description: Fast read-only Python code search over /workspace (definitions incl. async, file outlines, bodies, references). Output is capped and never fails.
---

Call it with `run_skill_script(skill_name="code-search", file_path="scripts/code_search.py", args=[...])`:

- `["find", "NAME", "NAME2"]`: where each function, class or method is defined, as `path:line kind Qualified.name(signature)`. A miss lists the closest names.
- `["outline", "path/to/file.py"]`: file skeleton with line numbers.
- `["show", "NAME"]`: body of the best match with line numbers.
- `["refs", "NAME"]`: call sites and imports with the enclosing function.
- `["grep", "TEXT"]`: files ranked by match count, then the first hits.

Pass specific identifiers from the issue (CamelCase, snake_case, dotted names), not plain words. A file that shows up for several identifiers is usually the one to fix.
