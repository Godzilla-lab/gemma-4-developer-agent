#!/usr/bin/env python3
"""Write ONE notebook cell that runs our packaged submission(s) on Kaggle's 4xL4.

The cell reproduces the organizers' starter notebook (wheelhouse install, vLLM
start, swegemma Evaluator) but swaps in our agents, embedded as base64 so nothing
needs uploading. Several zips can be given: they run one after another on the
same tasks in the same session (vLLM starts once; thinking on/off is a per-request
setting), and the cell ends with one comparison table.

Usage:
    python3 scripts/make_kaggle_eval_cells.py dist/anchor/submission.zip dist/anchor-think/submission.zip \
        --out kaggle_full_test.txt

Notebook needs: accelerator GPU L4 x4, internet OFF, and three inputs attached
(the competition, the metric/gemma-4-developer-agent-wheelhouse dataset, the
google/gemma-4 model variation gemma-4-31b-it-qat-w4a16-ct).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def variant_name(zip_path: Path) -> str:
    """dist/anchor/submission.zip -> anchor; foo.zip -> foo."""
    return zip_path.parent.name if zip_path.name == 'submission.zip' else zip_path.stem


def zips_block(zips: list[Path]) -> str:
    lines = ['ZIPS = {  # name: base64 zip (sha256 prefix in the comment)']
    for z in zips:
        data = z.read_bytes()
        sha = hashlib.sha256(data).hexdigest()[:12]
        lines.append(f'    {variant_name(z)!r}: "{base64.b64encode(data).decode()}",  # {z.as_posix()} {sha}')
    lines.append('}')
    return '\n'.join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('zips', nargs='+', type=Path)
    ap.add_argument('--out', default='kaggle_full_test.txt')
    ap.add_argument('--n-per-repo', default="{'rich': 12, 'fastapi': 6, 'httpx': 1, 'requests': 2}",
                    help='python dict literal: tasks per repo, in this order')
    a = ap.parse_args()
    names = [variant_name(z) for z in a.zips]
    if len(set(names)) != len(names):
        raise SystemExit(f'variant names must be unique, got {names}')
    template = (HERE / 'kaggle_full_setup.tmpl').read_text()
    text = template.replace('{zips_block}', zips_block(a.zips)).replace('{n_per_repo}', a.n_per_repo)
    Path(a.out).write_text(text)
    print(f'wrote {a.out} ({len(text):,} chars) for {", ".join(names)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
