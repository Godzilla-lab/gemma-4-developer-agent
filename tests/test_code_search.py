"""Subprocess tests for submission/skills/python-bugfix/scripts/code_search.py."""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "submission" / "skills" / "python-bugfix" / "scripts" / "code_search.py"


@pytest.fixture
def fixture_repo(tmp_path):
    root = tmp_path / "workspace"
    pkg = root / "mypkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("from .core import Widget\n")
    (pkg / "core.py").write_text(textwrap.dedent('''
        """Core module."""
        import asyncio

        DEFAULT_TIMEOUT = 30


        class Widget:
            """A widget."""

            def __init__(self, name: str) -> None:
                self.name = name

            def render(self, width: int = 80) -> str:
                return self.name * width

            async def fetch(self, url):
                await asyncio.sleep(0)
                return url


        def build_widget(name):
            return Widget(name)


        async def fetch_all(urls):
            w = Widget("x")
            return [await w.fetch(u) for u in urls]
    '''))
    (pkg / "broken.py").write_text("def broken(:\n    pass\n")
    (root / "README.md").write_text("Use build_widget to make a Widget.\n")
    tests = root / "tests"
    tests.mkdir()
    (tests / "test_core.py").write_text(textwrap.dedent('''
        from mypkg.core import build_widget, fetch_all

        def test_build():
            assert build_widget("a").render(2) == "aa"
    '''))
    (root / ".git").mkdir()
    (root / ".git" / "ignored.py").write_text("def hidden_in_git(): pass\n")
    return root


def run(root, *args, cache_dir=None):
    env = dict(os.environ, CODE_SEARCH_ROOT=str(root))
    if cache_dir is not None:
        env["CODE_SEARCH_CACHE_DIR"] = str(cache_dir)
    proc = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=60)
    return proc


def test_find_sync_async_and_methods(fixture_repo, tmp_path):
    proc = run(fixture_repo, "find", "fetch_all", "Widget.fetch", "render", cache_dir=tmp_path)
    assert proc.returncode == 0
    out = proc.stdout
    assert "mypkg/core.py:26  async def  fetch_all(urls)" in out
    assert "mypkg/core.py:17  async method  Widget.fetch(self, url)" in out
    assert "mypkg/core.py:14  method  Widget.render(self, width: int=...) -> str" in out


def test_find_match_order_and_suggestions(fixture_repo, tmp_path):
    exact = run(fixture_repo, "find", "Widget", cache_dir=tmp_path).stdout
    assert exact.startswith("Widget (1 exact match)")
    assert "class  Widget" in exact
    ci = run(fixture_repo, "find", "widget", cache_dir=tmp_path).stdout
    assert "case-insensitive" in ci
    sub = run(fixture_repo, "find", "etch", cache_dir=tmp_path).stdout
    assert "substring" in sub and "fetch_all" in sub and "Widget.fetch" in sub
    proc = run(fixture_repo, "find", "build_wdget", cache_dir=tmp_path)
    assert proc.returncode == 0
    assert "no match for 'build_wdget'" in proc.stdout
    assert "closest names:" in proc.stdout and "build_widget" in proc.stdout


def test_find_skips_tests_git_and_broken(fixture_repo, tmp_path):
    out = run(fixture_repo, "find", "test_build", "hidden_in_git", "broken", cache_dir=tmp_path).stdout
    assert "no match for 'test_build'" in out
    assert "no match for 'hidden_in_git'" in out
    assert "no match for 'broken'" in out
    with_tests = run(fixture_repo, "find", "test_build", "--tests", cache_dir=tmp_path).stdout
    assert "tests/test_core.py:4  def  test_build()" in with_tests


def test_outline(fixture_repo, tmp_path):
    out = run(fixture_repo, "outline", "mypkg/core.py", cache_dir=tmp_path).stdout
    assert "assign DEFAULT_TIMEOUT" in out
    assert "class Widget" in out
    assert "async method fetch(self, url)" in out
    assert "async def fetch_all(urls)" in out
    missing = run(fixture_repo, "outline", "nope/core.py", cache_dir=tmp_path)
    assert missing.returncode == 0 and "no such file" in missing.stdout and "mypkg/core.py" in missing.stdout
    broken = run(fixture_repo, "outline", "mypkg/broken.py", cache_dir=tmp_path)
    assert broken.returncode == 0 and "cannot parse" in broken.stdout


def test_show_body_and_max_lines(fixture_repo, tmp_path):
    out = run(fixture_repo, "show", "fetch_all", cache_dir=tmp_path).stdout
    assert "   26  async def fetch_all(urls):" in out
    assert "   28      return [await w.fetch(u) for u in urls]" in out
    short = run(fixture_repo, "show", "Widget", "--max-lines", "2", cache_dir=tmp_path).stdout
    assert "    8  class Widget:" in short
    assert "truncated after 2 lines" in short
    many = run(fixture_repo, "show", "et", cache_dir=tmp_path).stdout  # substring, > 3 matches
    assert "matches for 'et'; pick one" in many


def test_refs(fixture_repo, tmp_path):
    out = run(fixture_repo, "refs", "Widget", cache_dir=tmp_path).stdout
    assert "mypkg/core.py:23  in build_widget  return Widget(name)" in out
    assert "mypkg/core.py:27  in fetch_all  w = Widget(\"x\")" in out
    assert "mypkg/__init__.py:1  in <module>  from .core import Widget" in out
    none = run(fixture_repo, "refs", "nothing_here", cache_dir=tmp_path)
    assert none.returncode == 0 and "no references" in none.stdout


def test_grep_counts_and_text_files(fixture_repo, tmp_path):
    out = run(fixture_repo, "grep", "build_widget", cache_dir=tmp_path).stdout
    lines = out.splitlines()
    assert lines[0].startswith("2 files match 'build_widget'")
    assert "   1  mypkg/core.py" in out
    assert "   1  README.md" in out
    assert "README.md:1  Use build_widget to make a Widget." in out
    assert "tests/test_core.py" not in out
    none = run(fixture_repo, "grep", "zzz_not_present", cache_dir=tmp_path)
    assert none.returncode == 0 and "no match" in none.stdout


def test_output_cap_and_exit_codes(fixture_repo, tmp_path):
    big = fixture_repo / "mypkg" / "big.py"
    big.write_text("".join("def gen_func_%04d(a, b, c):\n    return a\n\n" % i for i in range(400)))
    proc = run(fixture_repo, "find", "gen_func", cache_dir=tmp_path)
    assert proc.returncode == 0
    assert len(proc.stdout) <= 3500
    proc = run(fixture_repo, "grep", "gen_func", cache_dir=tmp_path)
    assert proc.returncode == 0 and len(proc.stdout) <= 3500
    for args in (("bogus",), (), ("find",), ("show",), ("outline",), ("refs",), ("grep",)):
        proc = run(fixture_repo, *args, cache_dir=tmp_path)
        assert proc.returncode == 0, args
        assert proc.stdout.strip(), args
    proc = run(tmp_path / "does-not-exist", "find", "x", cache_dir=tmp_path)
    assert proc.returncode == 0 and "does not exist" in proc.stdout


def test_cache_is_written_and_invalidated(fixture_repo, tmp_path):
    run(fixture_repo, "find", "Widget", cache_dir=tmp_path)
    cache = tmp_path / ".code_search_index.json"
    assert cache.exists()
    core = fixture_repo / "mypkg" / "core.py"
    core.write_text(core.read_text() + "\n\ndef added_later():\n    pass\n")
    os.utime(core, (core.stat().st_atime, core.stat().st_mtime + 10))
    out = run(fixture_repo, "find", "added_later", cache_dir=tmp_path).stdout
    assert "def  added_later()" in out
