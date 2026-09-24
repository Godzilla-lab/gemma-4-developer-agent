#!/usr/bin/env python3
"""Check a submission against the real Google ADK and google-genai schemas.

validate_submission.py re-implements the harness rules from its README. This
script is a second, independent check: it loads every agent config in the
tree and validates it with the upstream pydantic models, so a misspelled or
unsupported field fails here instead of costing a daily submission.

- Every agent's top-level keys must be fields of google.adk LlmAgentConfig
  (plus the harness-only keys `adapter` and `skills`, reported separately).
- Every generate_content_config must validate as google.genai
  GenerateContentConfig, which rejects unknown fields.

Needs google-adk (install it in a separate virtualenv; it pins its own
dependencies):
    python3 -m venv .adkenv && .adkenv/bin/pip install google-adk pyyaml
    .adkenv/bin/python scripts/check_adk_schema.py submission
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_submission import Report, collect_agents, find_root_config  # noqa: E402

HARNESS_ONLY_KEYS = {"adapter", "skills"}


def check(root: Path) -> int:
    from google.adk.agents.llm_agent_config import LlmAgentConfig
    from google.genai import types

    fields = set(LlmAgentConfig.model_fields)
    root = root.resolve()
    rep = Report()
    root_cfg = find_root_config(root, rep)
    if root_cfg is None:
        print("\n".join(f"ERROR: {e}" for e in rep.errors))
        return 1
    failures = 0
    for agent in collect_agents(root_cfg, root, rep):
        unknown = sorted(k for k in agent.cfg if k not in fields and k not in HARNESS_ONLY_KEYS)
        harness_only = sorted(k for k in agent.cfg if k in HARNESS_ONLY_KEYS)
        try:
            types.GenerateContentConfig.model_validate(agent.cfg.get("generate_content_config") or {})
            gcc = "ok"
        except Exception as exc:  # noqa: BLE001 - report every schema failure
            gcc = "INVALID: " + str(exc).splitlines()[0]
            failures += 1
        if unknown:
            failures += 1
        print(f"{agent.where}: unknown keys={unknown or 'none'}; harness-only keys={harness_only or 'none'}; "
              f"generate_content_config {gcc}")
    for e in rep.errors:
        print(f"ERROR: {e}")
        failures += 1
    print("OK" if failures == 0 else f"FAILED: {failures} problem(s)")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission_dir", nargs="?", default="submission")
    args = parser.parse_args(argv)
    return check(Path(args.submission_dir))


if __name__ == "__main__":
    sys.exit(main())
