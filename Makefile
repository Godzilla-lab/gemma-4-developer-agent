PY ?= python3

.PHONY: install validate package anchor test stats check-adk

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

# Second, independent check against the real google-adk / google-genai schemas.
# Needs a separate venv: python3 -m venv .adkenv && .adkenv/bin/pip install google-adk pyyaml
check-adk:
	.adkenv/bin/python scripts/check_adk_schema.py submission
