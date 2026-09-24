#!/usr/bin/env python3
"""Summarize the public dev tasks (tasks.jsonl) to guide prompt and skill tuning.

Reports, per repository and overall: how many files and lines the reference
fixes touch, which source files change most often, and how long the problem
statements are. Use --show to print one task in full.

Usage:
    python3 scripts/task_stats.py [--tasks data/tasks.jsonl] [--json] [--show fastapi_11194]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path


def parse_patch(patch: str) -> dict:
    files: list[str] = []
    added = removed = hunks = 0
    for line in patch.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            if path != "/dev/null":
                files.append(path[2:] if path.startswith("b/") else path)
        elif line.startswith("@@"):
            hunks += 1
        elif line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
    return {"files": files, "added": added, "removed": removed, "hunks": hunks}


def load_tasks(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def describe(values: list[int]) -> dict:
    if not values:
        return {}
    return {
        "min": min(values),
        "median": statistics.median(values),
        "mean": round(statistics.mean(values), 1),
        "max": max(values),
    }


def summarize(tasks: list[dict]) -> dict:
    by_repo: dict[str, list[dict]] = defaultdict(list)
    for t in tasks:
        by_repo[t.get("repo", "?")].append(t)

    def block(ts: list[dict]) -> dict:
        fixes = [parse_patch(t.get("patch", "")) for t in ts]
        tests = [parse_patch(t.get("test_patch", "")) for t in ts]
        file_counter = Counter(f for fx in fixes for f in fx["files"])
        return {
            "tasks": len(ts),
            "fix_files": describe([len(fx["files"]) for fx in fixes]),
            "fix_lines_changed": describe([fx["added"] + fx["removed"] for fx in fixes]),
            "fix_hunks": describe([fx["hunks"] for fx in fixes]),
            "single_file_fixes": sum(len(fx["files"]) == 1 for fx in fixes),
            "new_files_in_fix": sum(
                "new file mode" in t.get("patch", "") for t in ts
            ),
            "test_files": describe([len(tp["files"]) for tp in tests]),
            "problem_chars": describe([len(t.get("problem_statement", "")) for t in ts]),
            "with_hints": sum(bool((t.get("hints_text") or "").strip()) for t in ts),
            "top_fix_files": file_counter.most_common(10),
        }

    return {
        "overall": block(tasks),
        "by_repo": {repo: block(ts) for repo, ts in sorted(by_repo.items())},
    }


def print_block(title: str, b: dict) -> None:
    print(f"\n== {title} ({b['tasks']} tasks) ==")
    for key in ("fix_files", "fix_lines_changed", "fix_hunks", "test_files", "problem_chars"):
        d = b[key]
        if d:
            print(f"  {key:<18} min {d['min']:<5} median {d['median']:<6} mean {d['mean']:<7} max {d['max']}")
    print(f"  single-file fixes  {b['single_file_fixes']}/{b['tasks']}")
    print(f"  fixes adding files {b['new_files_in_fix']}")
    print(f"  tasks with hints   {b['with_hints']}")
    print("  most-changed files:")
    for path, n in b["top_fix_files"]:
        print(f"    {n:>3}  {path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", default="data/tasks.jsonl")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--show", metavar="INSTANCE_ID", help="print one task in full")
    args = parser.parse_args(argv)

    path = Path(args.tasks)
    if not path.is_file():
        print(f"{path} not found. Download tasks.jsonl from the competition Data tab into data/.")
        return 1
    tasks = load_tasks(path)

    if args.show:
        match = [t for t in tasks if t.get("instance_id") == args.show]
        if not match:
            print(f"no task with instance_id {args.show}")
            return 1
        t = match[0]
        for key in ("instance_id", "repo", "base_commit", "created_at"):
            print(f"{key}: {t.get(key)}")
        for key in ("problem_statement", "hints_text", "patch", "test_patch"):
            print(f"\n----- {key} -----\n{t.get(key) or '(empty)'}")
        return 0

    stats = summarize(tasks)
    if args.json:
        json.dump(stats, sys.stdout, indent=2)
        print()
        return 0
    print_block("ALL REPOS", stats["overall"])
    for repo, b in stats["by_repo"].items():
        print_block(repo, b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
