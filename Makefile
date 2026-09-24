PY ?= python3

.PHONY: install validate package anchor test stats harness-check

install:
	$(PY) -m pip install -r requirements-dev.txt

validate:
	$(PY) scripts/validate_submission.py submission

package:
	$(PY) scripts/package_submission.py --src submission --out dist/full/submission.zip

anchor:
	$(PY) scripts/package_submission.py --variant anchor --out dist/anchor/submission.zip

test:
	$(PY) -m pytest -q

stats:
	$(PY) scripts/task_stats.py --tasks data/tasks.jsonl

# Compile with the OFFICIAL competition compiler (setup: see scripts/compile_with_harness.py).
harness-check: package anchor
	.harnessenv/bin/python scripts/compile_with_harness.py dist/anchor/submission.zip
	.harnessenv/bin/python scripts/compile_with_harness.py dist/full/submission.zip
