#!/usr/bin/env python3
"""Validate submission/ and zip it into dist/submission.zip.

`agent.yaml` sits at the archive root, as the harness requires. The zip is
deterministic (sorted entries, fixed timestamps), so rebuilding an unchanged
submission gives byte-identical output.

Usage:
    python3 scripts/package_submission.py [--src submission] [--out dist/submission.zip]
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_submission import iter_submission_files, validate  # noqa: E402

FIXED_DATE = (2026, 1, 1, 0, 0, 0)


def build_zip(src: Path, out: Path) -> list[str]:
    out.parent.mkdir(parents=True, exist_ok=True)
    names: list[str] = []
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in iter_submission_files(src):
            if path.is_symlink():
                raise ValueError(f"refusing to package symlink: {path}")
            arcname = path.relative_to(src).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())
            names.append(arcname)
    return names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", default="submission")
    parser.add_argument("--out", default="dist/submission.zip")
    args = parser.parse_args(argv)
    src, out = Path(args.src).resolve(), Path(args.out)

    rep = validate(src)
    for w in rep.warnings:
        print(f"WARNING: {w}")
    if not rep.ok:
        for e in rep.errors:
            print(f"ERROR: {e}")
        print("Not packaging: fix the errors above.")
        return 1

    names = build_zip(src, out)
    size = out.stat().st_size
    print(f"Wrote {out} ({len(names)} files, {size:,} bytes compressed)")
    for n in names:
        print(f"  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
