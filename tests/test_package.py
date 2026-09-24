import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import package_submission  # noqa: E402
from task_stats import parse_patch  # noqa: E402


def test_zip_has_agent_yaml_at_root(tmp_path):
    out = tmp_path / "submission.zip"
    assert package_submission.main(["--src", str(REPO / "submission"), "--out", str(out)]) == 0
    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
        assert "agent.yaml" in names
        assert not any(n.startswith("submission/") for n in names)
        assert "skills/python-bugfix/SKILL.md" in names
        assert zf.testzip() is None


def test_zip_is_deterministic(tmp_path):
    a, b = tmp_path / "a.zip", tmp_path / "b.zip"
    package_submission.build_zip(REPO / "submission", a)
    package_submission.build_zip(REPO / "submission", b)
    assert a.read_bytes() == b.read_bytes()


def test_invalid_submission_is_not_packaged(tmp_path):
    src = tmp_path / "bad"
    src.mkdir()
    (src / "notes.docx").write_bytes(b"\0")
    out = tmp_path / "out.zip"
    assert package_submission.main(["--src", str(src), "--out", str(out)]) == 1
    assert not out.exists()


def test_parse_patch_counts():
    patch = (
        "diff --git a/pkg/x.py b/pkg/x.py\n--- a/pkg/x.py\n+++ b/pkg/x.py\n"
        "@@ -1,2 +1,2 @@\n-old\n+new\n context\n"
        "diff --git a/pkg/new.py b/pkg/new.py\nnew file mode 100644\n--- /dev/null\n+++ b/pkg/new.py\n"
        "@@ -0,0 +1 @@\n+hello\n"
    )
    p = parse_patch(patch)
    assert p["files"] == ["pkg/x.py", "pkg/new.py"]
    assert (p["added"], p["removed"], p["hunks"]) == (2, 1, 2)
