PY ?= python3

.PHONY: install validate package anchor test stats

install:
	$(PY) -m pip install -r requirements-dev.txt

validate:
	$(PY) scripts/validate_submission.py submission

package:
	$(PY) scripts/package_submission.py --src submission --out dist/submission.zip

anchor:
	$(PY) scripts/package_submission.py --variant anchor --out dist/anchor.zip

test:
	$(PY) -m pytest -q

stats:
	$(PY) scripts/task_stats.py --tasks data/tasks.jsonl
