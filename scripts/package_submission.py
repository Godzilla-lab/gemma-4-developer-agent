#!/usr/bin/env python3
"""Validate submission/ and zip it into dist/submission.zip.

`agent.yaml` sits at the archive root, as the harness requires. Only files the
agent tree actually references (configs, !include targets, skill and adapter
directories) are packed. The zip is deterministic (sorted entries, fixed
timestamps), so rebuilding an unchanged submission gives byte-identical output.

With --variant NAME, variants/NAME/agent.yaml replaces the root config and the
prompts, configs and skills it references are taken from submission/.

Usage:
    python3 scripts/package_submission.py [--src submission] [--variant anchor] [--out dist/submission.zip]
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_submission import (  # noqa: E402
    ROOT_CONFIG_NAMES,
    iter_submission_files,
    referenced_files,
    validate,
)

FIXED_DATE = (2026, 1, 1, 0, 0, 0)
REPO = Path(__file__).resolve().parents[1]


def build_zip(src: Path, out: Path) -> list[str]:
    """Zip the files the agent tree references, with paths relative to src."""
    src = src.resolve()
    keep = referenced_files(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    names: list[str] = []
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in iter_submission_files(src):
            if path.is_symlink():
                raise ValueError(f"refusing to package symlink: {path}")
            if path.resolve() not in keep:
                continue
            arcname = path.relative_to(src).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())
            names.append(arcname)
    return names


def stage_variant(src: Path, variant_dir: Path, stage: Path) -> Path:
    """Copy src into stage and swap in the variant's root config."""
    shutil.copytree(src, stage, symlinks=True)
    for name in ROOT_CONFIG_NAMES:
        (stage / name).unlink(missing_ok=True)
    shutil.copy(variant_dir / "agent.yaml", stage / "agent.yaml")
    # A variant may carry its own per-task budgets.
    if (variant_dir / "eval_config.yaml").is_file():
        shutil.copy(variant_dir / "eval_config.yaml", stage / "eval_config.yaml")
    return stage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", default=str(REPO / "submission"))
    parser.add_argument("--variant", help="name of a directory under variants/ holding an agent.yaml")
    parser.add_argument("--out", help="output zip (default dist/<variant or full>/submission.zip; "
                                      "Kaggle requires the file to be named submission.zip)")
    args = parser.parse_args(argv)
    src = Path(args.src).resolve()
    out = Path(args.out or (REPO / "dist" / (args.variant or "full") / "submission.zip"))

    with tempfile.TemporaryDirectory() as tmp:
        if args.variant:
            variant_dir = REPO / "variants" / args.variant
            if not (variant_dir / "agent.yaml").is_file():
                print(f"ERROR: {variant_dir}/agent.yaml not found")
                return 1
            src = stage_variant(src, variant_dir, Path(tmp) / "stage")

        rep = validate(src)
        for w in rep.warnings:
            print(f"WARNING: {w}")
        if not rep.ok:
            for e in rep.errors:
                print(f"ERROR: {e}")
            print("Not packaging: fix the errors above.")
            return 1

        names = build_zip(src, out)

    print(f"Wrote {out} ({len(names)} files, {out.stat().st_size:,} bytes compressed)")
    for n in names:
        print(f"  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
