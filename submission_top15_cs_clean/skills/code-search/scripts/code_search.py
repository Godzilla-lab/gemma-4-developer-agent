"""Bounded, async-aware code search for the python-bugfix skill.

Usage (argv[1] is the command):
    find NAME [NAME ...] [--tests]      definitions matching NAME(s)
    outline PATH                        file skeleton with line numbers
    show NAME [--max-lines N] [--tests] body of the best match
    refs NAME                           references and import lines, cap 40
    grep TERM                           files with counts, then first hits

Root is /workspace unless CODE_SEARCH_ROOT is set. Standard library only.
Output is capped at 3500 chars and the exit code is always 0.
"""

import ast
import difflib
import json
import os
import re
import sys

ROOT = os.environ.get("CODE_SEARCH_ROOT") or "/workspace"
CACHE = os.path.join(os.environ.get("CODE_SEARCH_CACHE_DIR") or "/tmp", ".code_search_index.json")
OUTPUT_CAP = 3500
MAX_FILE_BYTES = 400 * 1024
MAX_TEXT_BYTES = 200 * 1024
SKIP_DIRS = {".git", "node_modules", "build", "dist", ".venv", "venv", "__pycache__", ".tox", ".eggs"}
TEXT_EXT = {".md", ".rst", ".txt", ".toml", ".cfg", ".ini", ".yaml", ".yml", ".json"}
DOC_RE = re.compile(r"(^|/)(docs?|docs_src|examples?|benchmarks?|samples?)(/|$)")
TEST_RE = re.compile(r"(^|/)(tests?|testing)(/|$)|(^|/)(test_[^/]*|[^/]*_test)\.py$|(^|/)conftest\.py$")

_out = []
_len = 0
_truncated = False


def emit(line=""):
    """Append a line to the output buffer, honouring the global cap."""
    global _len, _truncated
    if _truncated:
        return
    line = str(line)
    if _len + len(line) + 1 > OUTPUT_CAP - 40:
        _out.append("... [output truncated at %d chars]" % OUTPUT_CAP)
        _truncated = True
        return
    _out.append(line)
    _len += len(line) + 1


def flush():
    sys.stdout.write("\n".join(_out) + ("\n" if _out else ""))
    sys.stdout.flush()


def is_test_path(rel):
    return bool(TEST_RE.search(rel))


def is_doc_path(rel):
    return bool(DOC_RE.search(rel))


def rank_key(rel):
    """Library code first, then docs/examples, then tests; shallow paths first."""
    return (is_test_path(rel), is_doc_path(rel), rel.count("/"), rel)


def walk_files(exts):
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.endswith(".egg-info"))
        for fn in sorted(filenames):
            ext = os.path.splitext(fn)[1]
            if ext in exts:
                yield os.path.join(dirpath, fn)


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


# ---------------------------------------------------------------- indexing


def _short_ann(node, depth=0):
    """Compact annotation text: unwrap Annotated[X, ...] and cap the length."""
    if node is None:
        return ""
    if isinstance(node, ast.Subscript):
        base = getattr(node.value, "id", None) or getattr(node.value, "attr", None)
        if base == "Annotated":
            inner = node.slice
            if isinstance(inner, ast.Tuple) and inner.elts:
                return _short_ann(inner.elts[0], depth + 1)
    try:
        text = " ".join(ast.unparse(node).split())
    except Exception:
        return "..."
    return text if len(text) <= 40 else text[:37] + "..."


def signature(node):
    a = node.args
    parts = []
    pos = list(getattr(a, "posonlyargs", [])) + list(a.args)
    n_defaults = len(a.defaults)
    for i, arg in enumerate(pos):
        text = arg.arg
        if arg.annotation is not None:
            text += ": " + _short_ann(arg.annotation)
        if i >= len(pos) - n_defaults:
            text += "=..."
        parts.append(text)
        if a.posonlyargs and i == len(a.posonlyargs) - 1:
            parts.append("/")
    if a.vararg is not None:
        parts.append("*" + a.vararg.arg)
    elif a.kwonlyargs:
        parts.append("*")
    for arg, default in zip(a.kwonlyargs, a.kw_defaults):
        text = arg.arg
        if arg.annotation is not None:
            text += ": " + _short_ann(arg.annotation)
        if default is not None:
            text += "=..."
        parts.append(text)
    if a.kwarg is not None:
        parts.append("**" + a.kwarg.arg)
    sig = "(" + ", ".join(parts) + ")"
    if len(sig) > 160:
        sig = sig[:157] + "...)"
    if getattr(node, "returns", None) is not None:
        sig += " -> " + _short_ann(node.returns)
    return sig


def index_file(path):
    """Return a list of definition dicts for one file, or None if unparsable."""
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, "rb") as fh:
            src = fh.read()
        tree = ast.parse(src, filename=path)
    except (SyntaxError, ValueError, UnicodeDecodeError, OSError, RecursionError):
        return None
    defs = []

    def visit(node, prefix, depth):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                kind = "async def" if isinstance(child, ast.AsyncFunctionDef) else "def"
                if prefix:
                    kind = "async method" if isinstance(child, ast.AsyncFunctionDef) else "method"
                qual = prefix + child.name
                defs.append({"n": child.name, "q": qual, "k": kind, "l": child.lineno,
                             "e": getattr(child, "end_lineno", child.lineno), "s": signature(child)})
                if depth < 3:
                    visit(child, qual + ".", depth + 1)
            elif isinstance(child, ast.ClassDef):
                qual = prefix + child.name
                bases = [_short_ann(b) for b in child.bases]
                defs.append({"n": child.name, "q": qual, "k": "class", "l": child.lineno,
                             "e": getattr(child, "end_lineno", child.lineno),
                             "s": "(" + ", ".join(bases) + ")" if bases else ""})
                if depth < 3:
                    visit(child, qual + ".", depth + 1)
            elif isinstance(child, (ast.If, ast.Try, ast.With, ast.For, ast.While)) and not prefix:
                visit(child, prefix, depth)

    visit(tree, "", 0)
    return defs


def load_index():
    """Parse every .py under ROOT, reusing /tmp cache entries whose mtime matches."""
    cache = {}
    try:
        with open(CACHE) as fh:
            data = json.load(fh)
        if data.get("root") == ROOT:
            cache = data.get("files", {})
    except Exception:
        cache = {}
    files = {}
    dirty = False
    for path in walk_files({".py"}):
        r = rel(path)
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            continue
        ent = cache.get(r)
        if ent is not None and ent.get("m") == mtime:
            files[r] = ent
            continue
        files[r] = {"m": mtime, "d": index_file(path)}
        dirty = True
    if dirty or set(cache) != set(files):
        try:
            tmp = CACHE + ".%d" % os.getpid()
            with open(tmp, "w") as fh:
                json.dump({"root": ROOT, "files": files}, fh)
            os.replace(tmp, CACHE)
        except Exception:
            pass
    return files


def all_defs(index, include_tests):
    for r, ent in index.items():
        if ent.get("d") is None:
            continue
        if not include_tests and is_test_path(r):
            continue
        for d in ent["d"]:
            yield r, d


def fmt_def(r, d):
    return "%s:%d  %s  %s%s" % (r, d["l"], d["k"], d["q"], d["s"])


def suggest(name, index, include_tests):
    names = sorted({d["n"] for _, d in all_defs(index, include_tests)} |
                   {d["q"] for _, d in all_defs(index, include_tests)})
    close = difflib.get_close_matches(name, names, n=5, cutoff=0.5)
    if len(close) < 5:
        low = name.lower()
        for n in names:
            if low in n.lower() and n not in close:
                close.append(n)
            if len(close) >= 5:
                break
    return close[:5]


def match_defs(name, index, include_tests):
    """Return (tier, matches). tier 0 exact, 1 case-insensitive, 2 substring."""
    exact, ci, sub = [], [], []
    low = name.lower()
    dotted = "." in name
    for r, d in all_defs(index, include_tests):
        key = d["q"] if dotted else d["n"]
        if key == name or (dotted and d["q"].endswith("." + name)):
            exact.append((r, d))
        elif key.lower() == low or (dotted and d["q"].lower().endswith("." + low)):
            ci.append((r, d))
        elif low in d["q"].lower():
            sub.append((r, d))
    for tier, m in ((0, exact), (1, ci), (2, sub)):
        if m:
            return tier, sorted(m, key=lambda x: (rank_key(x[0]), x[1]["l"]))
    if dotted:
        # "obj.method" where obj is a variable, not a class: retry with the last segment
        return match_defs(name.rsplit(".", 1)[1], index, include_tests)
    return 3, []


# ---------------------------------------------------------------- commands


def pop_flag(args, flag, with_value=False, default=None):
    if flag not in args:
        return args, default
    i = args.index(flag)
    if with_value:
        val = args[i + 1] if i + 1 < len(args) else default
        return args[:i] + args[i + 2:], val
    return args[:i] + args[i + 1:], True


def cmd_find(args):
    args, include_tests = pop_flag(args, "--tests")
    if not args:
        emit("usage: find NAME [NAME ...] [--tests]")
        return
    index = load_index()
    for name in args:
        name = name.strip()
        if len(name) < 2:
            emit("skipping %r: name too short" % name)
            continue
        tier, matches = match_defs(name, index, include_tests)
        if not matches:
            emit("no match for %r" % name)
            close = suggest(name, index, include_tests)
            if close:
                emit("closest names: " + ", ".join(close))
            continue
        label = {0: "exact", 1: "case-insensitive", 2: "substring"}[tier]
        emit("%s (%d %s match%s)" % (name, len(matches), label, "" if len(matches) == 1 else "es"))
        for r, d in matches[:25]:
            emit(fmt_def(r, d))
        if len(matches) > 25:
            emit("... %d more" % (len(matches) - 25))


def cmd_outline(args):
    if not args:
        emit("usage: outline PATH")
        return
    target = args[0]
    path = target if os.path.isabs(target) else os.path.join(ROOT, target)
    if not os.path.isfile(path):
        cands = [r for r in load_index() if r.endswith(target.lstrip("./")) or os.path.basename(r) == os.path.basename(target)]
        emit("no such file: %s" % target)
        if cands:
            emit("did you mean: " + ", ".join(cands[:5]))
        return
    defs = index_file(path)
    if defs is None:
        emit("%s: cannot parse (syntax error or too large)" % rel(path))
        return
    emit("%s  (%d definitions)" % (rel(path), len(defs)))
    try:
        with open(path, "rb") as fh:
            tree = ast.parse(fh.read())
    except Exception:
        tree = None
    items = [(d["l"], "  " * d["q"].count(".") + "%s %s%s" % (d["k"], d["q"].split(".")[-1], d["s"])) for d in defs]
    if tree is not None:
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = []
                for t in targets:
                    try:
                        names.append(ast.unparse(t))
                    except Exception:
                        pass
                if names:
                    items.append((node.lineno, "assign " + ", ".join(names)))
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
    for line, text in sorted(items):
        emit("%5d  %s" % (line, text))


def cmd_show(args):
    args, include_tests = pop_flag(args, "--tests")
    args, max_lines = pop_flag(args, "--max-lines", True, "80")
    try:
        max_lines = max(1, int(max_lines))
    except ValueError:
        max_lines = 80
    if not args:
        emit("usage: show NAME [--max-lines N] [--tests]")
        return
    name = args[0].strip()
    if len(name) < 2:
        emit("name too short: %r" % name)
        return
    index = load_index()
    tier, matches = match_defs(name, index, include_tests)
    if not matches:
        emit("no match for %r" % name)
        close = suggest(name, index, include_tests)
        if close:
            emit("closest names: " + ", ".join(close))
        return
    if len(matches) > 3:
        emit("%d matches for %r; pick one by qualified name:" % (len(matches), name))
        for r, d in matches[:25]:
            emit(fmt_def(r, d))
        return
    r, d = matches[0]
    if len(matches) > 1:
        emit("showing first of %d matches (others: %s)" % (
            len(matches), "; ".join("%s:%d" % (rr, dd["l"]) for rr, dd in matches[1:])))
    emit(fmt_def(r, d))
    try:
        with open(os.path.join(ROOT, r), "rb") as fh:
            lines = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        emit("cannot read file")
        return
    start, end = d["l"], d["e"]
    # include decorators
    while start > 1 and lines[start - 2].lstrip().startswith("@"):
        start -= 1
    shown = 0
    for i in range(start, min(end, len(lines)) + 1):
        if shown >= max_lines:
            emit("... truncated after %d lines (body ends at line %d); use --max-lines or read_file" % (max_lines, end))
            break
        emit("%5d  %s" % (i, lines[i - 1].rstrip()))
        shown += 1


def enclosing(defs, lineno):
    best = None
    for d in defs or []:
        if d["l"] <= lineno <= d["e"] and (best is None or d["l"] >= best["l"]):
            best = d
    return best["q"] if best else "<module>"


def cmd_refs(args):
    if not args:
        emit("usage: refs NAME")
        return
    name = args[0].split(".")[-1]
    index = load_index()
    hits = []
    cap = 40
    for r, ent in sorted(index.items()):
        if ent.get("d") is None:
            continue
        path = os.path.join(ROOT, r)
        try:
            with open(path, "rb") as fh:
                src = fh.read()
            if name.encode() not in src:
                continue
            tree = ast.parse(src)
            lines = src.decode("utf-8", "replace").splitlines()
        except Exception:
            continue
        seen = set()
        for node in ast.walk(tree):
            ln = None
            if isinstance(node, ast.Name) and node.id == name:
                ln = node.lineno
            elif isinstance(node, ast.Attribute) and node.attr == name:
                ln = node.lineno
            elif isinstance(node, ast.ImportFrom) and any(a.name == name or a.asname == name for a in node.names):
                ln = node.lineno
            elif isinstance(node, ast.Import) and any(a.name.split(".")[-1] == name or a.asname == name for a in node.names):
                ln = node.lineno
            if ln is None or ln in seen:
                continue
            seen.add(ln)
            text = lines[ln - 1].strip() if ln - 1 < len(lines) else ""
            hits.append((rank_key(r), r, ln, enclosing(ent["d"], ln), text[:90]))
    hits.sort(key=lambda h: (h[0], h[2]))
    if not hits:
        emit("no references to %r" % name)
        close = suggest(name, index, True)
        if close:
            emit("closest names: " + ", ".join(close))
        return
    emit("%d reference%s to %r%s" % (len(hits), "" if len(hits) == 1 else "s", name,
                                       " (showing %d)" % cap if len(hits) > cap else ""))
    for _, r, ln, enc, text in hits[:cap]:
        emit("%s:%d  in %s  %s" % (r, ln, enc, text))


def cmd_grep(args):
    args, include_tests = pop_flag(args, "--tests")
    if not args:
        emit("usage: grep TERM")
        return
    term = " ".join(args)
    try:
        pat = re.compile(re.escape(term), re.IGNORECASE)
    except re.error:
        emit("bad pattern")
        return
    counts = []
    hits = []
    for path in walk_files({".py"} | TEXT_EXT):
        r = rel(path)
        if not include_tests and is_test_path(r):
            continue
        try:
            limit = MAX_FILE_BYTES if path.endswith(".py") else MAX_TEXT_BYTES
            if os.path.getsize(path) > limit:
                continue
            with open(path, "rb") as fh:
                src = fh.read().decode("utf-8", "replace")
        except OSError:
            continue
        n = 0
        for i, line in enumerate(src.splitlines(), 1):
            if pat.search(line):
                n += 1
                if len(hits) < 20:
                    hits.append((r, i, line.strip()[:100]))
        if n:
            counts.append((n, r))
    if not counts:
        emit("no match for %r" % term)
        index = load_index()
        close = suggest(term, index, True)
        if close:
            emit("closest names: " + ", ".join(close))
        return
    # .py library files first, then docs/examples, then other text; most hits first
    counts.sort(key=lambda x: (not x[1].endswith(".py"), is_doc_path(x[1]), -x[0], x[1]))
    emit("%d file%s match %r" % (len(counts), "" if len(counts) == 1 else "s", term))
    for n, r in counts[:30]:
        emit("%4d  %s" % (n, r))
    if len(counts) > 30:
        emit("... %d more files" % (len(counts) - 30))
    emit("first hits:")
    # re-order hits to follow the file ranking so top files show first
    rank = {r: i for i, (_, r) in enumerate(counts)}
    for r, i, text in sorted(hits, key=lambda h: (rank.get(h[0], 1 << 30), h[1]))[:20]:
        emit("%s:%d  %s" % (r, i, text))


COMMANDS = {"find": cmd_find, "outline": cmd_outline, "show": cmd_show, "refs": cmd_refs, "grep": cmd_grep}


def main(argv):
    if len(argv) < 2 or argv[1] not in COMMANDS:
        emit("usage: code_search.py {find|outline|show|refs|grep} ...")
        emit("  find NAME [NAME ...] [--tests]   definitions (functions, classes, methods, async)")
        emit("  outline PATH                     file skeleton")
        emit("  show NAME [--max-lines 80]       body of the best match")
        emit("  refs NAME                        references and imports (cap 40)")
        emit("  grep TERM                        files with counts, then first 20 hits")
        return
    if not os.path.isdir(ROOT):
        emit("root %s does not exist" % ROOT)
        return
    try:
        COMMANDS[argv[1]](list(argv[2:]))
    except Exception as exc:  # never fail the tool call
        emit("code_search error: %s: %s" % (type(exc).__name__, exc))


if __name__ == "__main__":
    main(sys.argv)
    flush()
    sys.exit(0)
