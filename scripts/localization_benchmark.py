"""Offline localization benchmark for skills/python-bugfix/scripts/code_search.py.

For every task in data/tasks.jsonl: check out the base commit of a local clone,
extract candidate identifiers from the problem statement, run `code_search.py
find` (one call, all identifiers) and `grep` (one call per identifier, first 5),
rank files by order of appearance, and score against the gold patch.
The baseline is `grep -rlF --include=*.py` over the same identifiers, files
ranked by how many identifiers they match.

    python3 scripts/localization_benchmark.py --repos <dir with rich/ fastapi/ requests/ httpx/>

Writes a markdown table to stdout and a JSON dump next to the repos.
"""

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "submission" / "skills" / "python-bugfix" / "scripts" / "code_search.py"
CLONE_NAME = {"Textualize/rich": "rich", "fastapi/fastapi": "fastapi", "psf/requests": "requests", "encode/httpx": "httpx"}
TEST_RE = re.compile(r"(^|/)(tests?|testing)(/|$)|(^|/)(test_[^/]*|[^/]*_test)\.py$|(^|/)conftest\.py$")
STOP = {
    "the", "and", "for", "with", "this", "that", "from", "import", "python", "true", "false", "none", "def",
    "class", "return", "self", "error", "issue", "bug", "when", "then", "also", "but", "not", "are", "was",
    "have", "has", "will", "should", "would", "could", "can", "get", "set", "use", "using", "used", "code",
    "file", "line", "example", "output", "expected", "actual", "version", "description", "discussion", "first",
    "check", "yes", "additional", "context", "operating", "system", "details", "commit", "readme", "docs",
    "traceback", "most", "recent", "call", "last", "print", "str", "int", "dict", "list", "object", "type",
    "value", "name", "key", "test", "tests", "pip", "pytest", "linux", "windows", "macos", "http", "https",
    "www", "com", "org", "github", "json", "html", "text", "utf", "main", "run", "add", "new", "one", "two",
    "like", "into", "does", "did", "want", "need", "make", "just", "some", "same", "here", "there", "what",
    "which", "where", "why", "how", "after", "before", "only", "any", "all", "each", "other", "more", "less",
    "still", "even", "very", "much", "many", "than", "them", "they", "you", "your", "our", "its", "been",
    "being", "because", "while", "about", "above", "below", "over", "under", "again", "please", "thanks",
    "hello", "hi", "problem", "solution", "fix", "fixed", "works", "work", "working", "instead", "possible",
    "confirm", "commit", "searched", "already", "found", "read", "documentation", "issue", "questions",
    "answer", "tried", "try", "following", "steps", "reproduce", "cannot", "doesnt", "isnt", "dont",
    "warning", "console", "table", "panel", "rich", "fastapi", "requests", "httpx", "starlette", "pydantic",
    "textualize", "encode", "psf", "response", "request", "print", "typing", "optional", "union", "annotated",
    "app", "api", "url", "path", "item", "items", "user", "users", "async", "await", "await", "session",
    "true", "false", "null", "byte", "bytes", "string", "strings", "number", "column", "columns", "row", "rows",
    "width", "height", "color", "style", "border", "left", "right", "top", "bottom", "center", "default",
    "environment", "install", "installed", "current", "latest", "master", "branch", "screenshot", "image",
    "field", "fields", "model", "models", "body", "query", "header", "headers", "param", "params", "post",
    "put", "delete", "patch", "status", "data", "result", "results", "message", "messages", "exception",
    "raise", "raised", "raises", "input", "inputs", "argument", "arguments", "function", "functions",
    "method", "methods", "module", "modules", "package", "packages", "python3", "site", "lib", "local",
    "home", "usr", "bin", "venv", "env", "true", "yield", "sys", "os", "open", "close", "start", "end",
    "stdout", "stderr", "utf8", "ascii", "unicode", "wide", "narrow", "big", "small", "long", "short",
}
CAMEL_RE = re.compile(r"\b[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]+)+\b")
SNAKE_RE = re.compile(r"\b[a-z_][a-z0-9]*_[a-z0-9_]+\b")
DOTTED_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]+)+\b")
TICK_RE = re.compile(r"`([^`\n]{2,80})`")
QUOTE_RE = re.compile(r"[\"']([A-Za-z_][A-Za-z0-9_.]{2,60})[\"']")
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
HUNK_RE = re.compile(r"^@@ .* @@\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", re.M)
DEF_RE = re.compile(r"^[-+ ]\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)", re.M)


def is_test(path):
    return bool(TEST_RE.search(path))


def gold_files(patch):
    files = []
    for m in re.finditer(r"^\+\+\+ b/(\S+)", patch, re.M):
        p = m.group(1)
        if p.endswith(".py") and not is_test(p) and p not in files:
            files.append(p)
    return files


def gold_functions(patch):
    names = set()
    for chunk in re.split(r"^diff --git |^--- a/", patch, flags=re.M):
        head = chunk.split("\n", 1)[0]
        if head.startswith("b/") or head.endswith(".py"):
            path = head.split("\t")[0].strip()
            path = path[2:] if path.startswith("b/") else path
            if is_test(path) or not path.endswith(".py"):
                continue
        names.update(HUNK_RE.findall(chunk))
        names.update(DEF_RE.findall(chunk))
    return names


def clean(tok):
    tok = tok.strip().strip("()[]{}<>:;,.!?\"'@*#")
    tok = re.sub(r"\(.*$", "", tok)
    return tok


def extract_identifiers(text, limit=12):
    """Candidate identifiers, in priority order, deduplicated."""
    cands = []
    body = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    body = re.sub(r"(?m)^(Traceback|  File |    at ).*$", " ", body)
    for m in TICK_RE.findall(body):
        for part in re.split(r"[\s=,]", m):
            part = clean(part)
            if IDENT_RE.match(part) and len(part) >= 3:
                cands.append(part)
    body = TICK_RE.sub(" ", body)
    body = re.sub(r"https?://\S+", " ", body)
    cands += [clean(t) for t in DOTTED_RE.findall(body)]
    cands += CAMEL_RE.findall(body)
    cands += SNAKE_RE.findall(body)
    cands += [clean(t) for t in QUOTE_RE.findall(body)]
    words = [w for w in re.findall(r"\b[a-z]{5,}\b", body) if w not in STOP]
    out = []
    for c in cands + words[:6]:
        if not c or not IDENT_RE.match(c) or len(c) < 3 or c.lower() in STOP:
            continue
        if re.fullmatch(r"[\d.]+", c) or c.count(".") > 3:
            continue
        if c.lower().endswith((".py", ".md", ".txt", ".json", ".html")) and "/" not in c:
            continue
        low = c.lower()
        if all(low != o.lower() for o in out):
            out.append(c)
        if len(out) >= limit:
            break
    return out


def run_script(root, args):
    env = dict(os.environ, CODE_SEARCH_ROOT=str(root))
    t = time.perf_counter()
    proc = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=120)
    return proc.stdout, time.perf_counter() - t, proc.returncode, len(proc.stdout)


def files_from_find(out):
    files = []
    for m in re.finditer(r"^(\S+\.py):\d+  ", out, re.M):
        if m.group(1) not in files:
            files.append(m.group(1))
    return files


def files_from_grep(out):
    files = []
    for m in re.finditer(r"^\s*\d+  (\S+\.py)$", out, re.M):
        if m.group(1) not in files:
            files.append(m.group(1))
    return files


def baseline_rank(root, idents):
    """grep -rlF per identifier over *.py (tests excluded); rank by number of identifiers matched."""
    score = defaultdict(int)
    order = {}
    for i, ident in enumerate(idents):
        t = time.perf_counter()
        proc = subprocess.run(
            ["grep", "-rlF", "--include=*.py", "--exclude-dir=.git", "--exclude-dir=tests", "--exclude-dir=test",
             "--exclude-dir=testing", "--", ident, "."], cwd=root, capture_output=True, text=True)
        dt = time.perf_counter() - t
        for line in proc.stdout.splitlines():
            p = line[2:] if line.startswith("./") else line
            if is_test(p):
                continue
            score[p] += 1
            order.setdefault(p, (i, len(order)))
        yield ident, dt
    ranked = sorted(score, key=lambda p: (-score[p], order[p]))
    baseline_rank.last = ranked


def hits(ranked, gold):
    gold = set(gold)
    top = ranked[:5]
    return (bool(top) and top[0] in gold), any(p in gold for p in top)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default=str(REPO / "data" / "tasks.jsonl"))
    ap.add_argument("--repos", required=True, help="directory holding rich/ fastapi/ requests/ httpx/ clones")
    ap.add_argument("--grep-idents", type=int, default=5, help="how many identifiers get a grep call")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv)

    tasks = [json.loads(l) for l in open(args.tasks) if l.strip()]
    if args.limit:
        tasks = tasks[: args.limit]
    per_repo = defaultdict(lambda: defaultdict(int))
    timings = defaultdict(list)
    base_timings = []
    max_out = 0
    rows = []
    for task in tasks:
        repo = task["repo"]
        root = Path(args.repos) / CLONE_NAME[repo]
        co = subprocess.run(["git", "-C", str(root), "checkout", "-q", "--force", task["base_commit"]],
                            capture_output=True, text=True)
        if co.returncode != 0:
            print("checkout failed for", task["instance_id"], co.stderr.strip()[:200], file=sys.stderr)
            per_repo[repo]["checkout_failed"] += 1
            continue
        subprocess.run(["git", "-C", str(root), "clean", "-qfdx", "-e", ".code_search_index.json"], capture_output=True)
        gold = gold_files(task["patch"])
        existing = [g for g in gold if (root / g).exists()]
        gfuncs = gold_functions(task["patch"])
        idents = extract_identifiers(task["problem_statement"])
        stats = per_repo[repo]
        stats["tasks"] += 1
        if not gold:
            stats["no_gold_py"] += 1
        if gold and not existing:
            stats["gold_new_file_only"] += 1
        if not idents:
            stats["no_idents"] += 1
        # code_search: one find call with every identifier, then grep per identifier
        find_out, dt, rc, n = run_script(root, ["find", *idents] if idents else ["find", "__nothing__"])
        timings[repo].append(("find", dt))
        max_out = max(max_out, n)
        assert rc == 0, task["instance_id"]
        ranked = files_from_find(find_out)
        # vote ranking: a file scores one point per identifier whose find or grep output lists it
        votes = defaultdict(set)
        for section in re.split(r"(?m)^(?=\S+ \(\d+ (?:exact|case-insensitive|substring) match)", find_out):
            head = section.split(" (", 1)[0]
            for p in files_from_find(section):
                votes[p].add(head.lower())
        for ident in idents[: args.grep_idents]:
            g_out, dt, rc, n = run_script(root, ["grep", ident])
            timings[repo].append(("grep", dt))
            max_out = max(max_out, n)
            assert rc == 0, task["instance_id"]
            for p in files_from_grep(g_out):
                votes[p].add(ident.lower())
                if p not in ranked:
                    ranked.append(p)
        first = {p: i for i, p in enumerate(ranked)}
        voted = sorted(votes, key=lambda p: (-len(votes[p]), first.get(p, 1 << 30)))
        h1, h5 = hits(ranked, gold)
        v1, v5 = hits(voted, gold)
        func_hit = any(re.search(r"\b%s\b" % re.escape(f), find_out) for f in gfuncs) if gfuncs else False
        for ident, dt in baseline_rank(root, idents):
            base_timings.append(dt)
        b_ranked = getattr(baseline_rank, "last", [])
        b1, b5 = hits(b_ranked, gold)
        if existing:
            stats["localizable"] += 1
            stats["hit1"] += h1
            stats["hit5"] += h5
            stats["vote1"] += v1
            stats["vote5"] += v5
            stats["base_hit1"] += b1
            stats["base_hit5"] += b5
        if gfuncs:
            stats["with_gold_func"] += 1
            stats["func_hit"] += func_hit
        rows.append({"id": task["instance_id"], "repo": repo, "gold": gold, "existing": existing,
                     "gold_funcs": sorted(gfuncs), "idents": idents, "ranked": ranked[:10], "voted": voted[:10], "v1": v1, "v5": v5,
                     "baseline": b_ranked[:10], "hit1": h1, "hit5": h5, "b1": b1, "b5": b5, "func_hit": func_hit})

    def pct(a, b):
        return "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "n/a"

    total = defaultdict(int)
    for stats in per_repo.values():
        for k, v in stats.items():
            total[k] += v
    print("| repo | tasks | localizable | Hit@1 cs order | Hit@5 cs order | Hit@1 cs vote | Hit@5 cs vote | Hit@1 grep -rl | Hit@5 grep -rl | gold func in find | find p50/max s | grep p50/max s |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for repo in list(per_repo) + ["ALL"]:
        s = total if repo == "ALL" else per_repo[repo]
        ts = [t for r in (per_repo if repo == "ALL" else [repo]) for t in timings[r]]
        f = [t for k, t in ts if k == "find"] or [0]
        g = [t for k, t in ts if k == "grep"] or [0]
        print("| %s | %d | %d | %s | %s | %s | %s | %s | %s | %s | %.2f/%.2f | %.2f/%.2f |" % (
            repo, s["tasks"], s["localizable"], pct(s["hit1"], s["localizable"]), pct(s["hit5"], s["localizable"]),
            pct(s["vote1"], s["localizable"]), pct(s["vote5"], s["localizable"]),
            pct(s["base_hit1"], s["localizable"]), pct(s["base_hit5"], s["localizable"]),
            pct(s["func_hit"], s["with_gold_func"]), statistics.median(f), max(f), statistics.median(g), max(g)))
    print()
    print("tasks without a non-test .py gold file: %d; gold file is new (not at base commit): %d; no identifiers extracted: %d"
          % (total["no_gold_py"], total["gold_new_file_only"], total["no_idents"]))
    print("largest code_search output: %d chars; baseline grep -rl p50/max: %.3f/%.3f s"
          % (max_out, statistics.median(base_timings) if base_timings else 0, max(base_timings) if base_timings else 0))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
