# General notes for any Python repository

## Orienting quickly
- `ls` the top level, then find the package directory (usually `src/<pkg>/` or `<pkg>/`). Tests live in `tests/`.
- `git log -n 5 --oneline` shows the most recent work; the fix often touches code near it.
- Read `pyproject.toml` or `setup.cfg` only if you need the supported Python versions or optional dependencies.

## Finding the right code
- Grep for exact strings from the issue: error messages, parameter names, warning text.
- If the issue shows a traceback, open the innermost frame in the package, not in the test or the user code.
- Look for sibling implementations that must stay consistent: sync and async variants, `__init__` and `copy`/`replace` methods, `__repr__`, `__eq__`, and every subclass that overrides the method you are changing.

## What hidden tests usually check
- The exact behavior described in the issue, including the exact exception type and, often, the message text. If the issue quotes an expected message, use it verbatim.
- That new parameters exist with the exact name used in the issue, with a default that keeps old behavior.
- That existing behavior is unchanged. Do not reformat, rename or reorder unrelated code.

## Patch hygiene
- Only library code belongs in the patch. No new test files, no repro scripts, no changes to pytest.ini or conftest.py.
- Do not add type-checking-only imports or new dependencies.
- Keep public exports consistent: if you add a public name, add it to `__all__` and to the package `__init__.py` where its siblings are exported.
- Before `submit_patch`, run `git status` and `git diff` and remove anything unintended.
