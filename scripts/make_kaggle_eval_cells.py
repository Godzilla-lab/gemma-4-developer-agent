#!/usr/bin/env python3
"""Write two notebook cells that run OUR submission in the organizers' Kaggle notebook.

The organizers' starter notebook (vLLM on 4xL4 + swegemma Evaluator) runs the
official sample agent. These cells swap in one of our packaged zips (embedded
as base64, so nothing needs uploading) and run a fixed spread of dev tasks
with our eval_config.yaml budgets, the way the scorer reads them.

Usage:
    python3 scripts/make_kaggle_eval_cells.py dist/anchor/submission.zip --out kaggle_cells.txt
With --full, write ONE cell (kaggle_full_setup.tmpl + cell B) for an empty notebook.
Otherwise paste cell A right after the notebook's section 2 (before the vLLM server
starts) and cell B in place of the section 5 code.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
from pathlib import Path

CELL_A = '''# === CELL A: use OUR agent instead of the sample (run after section 2, before section 4) ===
import base64, io, zipfile, shutil
ZIP_B64 = "{b64}"  # {name}, sha256 {sha}
AGENT_DIR = WORKING_DIR / 'our_submission'
shutil.rmtree(AGENT_DIR, ignore_errors=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode(ZIP_B64))).extractall(AGENT_DIR)
print('Our agent unpacked:', sorted(str(p.relative_to(AGENT_DIR)) for p in AGENT_DIR.rglob('*') if p.is_file()))
'''

CELL_B = '''# === CELL B: replaces the section 5 code. Runs our agent on a spread of dev tasks ===
import asyncio, concurrent.futures, time
import pandas as pd, yaml
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps._configs import EventsCompactionConfig
from swegemma.config import EvalConfig, build_submission_limits
from swegemma.evaluate import Evaluator

def run_sync(coro_or_fn, *args, **kwargs):
    fn = (lambda: coro_or_fn(*args, **kwargs)) if callable(coro_or_fn) else (lambda: coro_or_fn)
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(fn())).result()
    return asyncio.run(fn())

# Budgets exactly as the scorer reads them: only these four keys, missing = no limit.
ev = yaml.safe_load((AGENT_DIR / 'eval_config.yaml').read_text()).get('evaluation', {{}})
print('eval_config:', ev)

# Fixed spread across repos. Change N_PER_REPO for a bigger or smaller run (~4-5 min per task).
N_PER_REPO = {{'fastapi': 4, 'rich': 3, 'requests': 2, 'httpx': 1}}
picked = []
for repo, n in N_PER_REPO.items():
    picked += [t for t in tasks if t.repo.split('/')[-1] == repo][:n]
print('Tasks:', [t.instance_id for t in picked])

limits, gen_constraints = build_submission_limits()
eval_config = EvalConfig(
    tasks_path=TASKS_PATH,
    snapshots_dir=DATA_DIR / 'snapshots',
    results_dir=WORKING_DIR / 'results',
    submission_dir=AGENT_DIR,
    models=models,
    sandbox='subprocess',
    timeout_seconds=ev.get('timeout_seconds'),
    max_time_minutes=ev.get('max_time_minutes'),
    max_tool_calls=ev.get('max_tool_calls'),
    max_turns=ev.get('max_turns'),
    limits=limits,
    generation_constraints=gen_constraints,
    adapter_manifest=adapters,
    context_cache_config=ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10),
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=15, overlap_size=2, token_threshold=14336, event_retention_size=5,
    ),
    graph_dir=GRAPH_DIR,
    embeddings_dir=EMBEDDINGS_DIR,
    wheels_dir=DATA_DIR / 'wheels',
    verbose=False,
)
evaluator = Evaluator(eval_config)
rows = []
t0 = time.time()
for idx, task in enumerate(picked, start=1):
    try:
        r = run_sync(evaluator.evaluate_task, task=task, task_index=idx, total_tasks=len(picked))
        rows.append(dict(id=task.instance_id, resolved=bool(r.resolved), patch_chars=len(r.agent_patch or ''),
                         tool_calls=r.tool_calls, seconds=round(r.duration_seconds), exit_code=r.test_exit_code))
    except Exception as e:  # keep going; a crash here is exactly what we need to see
        rows.append(dict(id=task.instance_id, resolved=False, patch_chars=0, tool_calls=None,
                         seconds=None, exit_code=f'CRASH {{type(e).__name__}}: {{e}}'[:200]))
    print(rows[-1])

df = pd.DataFrame(rows)
df.to_csv(WORKING_DIR / 'our_eval.csv', index=False)
print('\\n==================== SUMMARY (send this) ====================')
print(df.to_string(index=False))
print(f"resolved {{df.resolved.sum()}}/{{len(df)}} | empty patches {{(df.patch_chars == 0).sum()}} | "
      f"total {{(time.time() - t0) / 60:.1f}} min")
'''


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('zip')
    ap.add_argument('--out', default='kaggle_cells.txt')
    ap.add_argument('--full', action='store_true',
                    help='one self-contained cell for an empty notebook (setup + vLLM + test)')
    a = ap.parse_args()
    data = Path(a.zip).read_bytes()
    sha = hashlib.sha256(data).hexdigest()[:12]
    fmt = dict(b64=base64.b64encode(data).decode(), name=Path(a.zip).as_posix(), sha=sha)
    if a.full:
        setup = (Path(__file__).parent / 'kaggle_full_setup.tmpl').read_text()
        text = setup.format(**fmt) + CELL_B.format().split('\n', 1)[1]
    else:
        text = CELL_A.format(**fmt) + '\n\n' + CELL_B.format()
    Path(a.out).write_text(text)
    print(f'wrote {a.out} ({len(text):,} chars) for {a.zip} sha {sha}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
