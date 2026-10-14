#!/usr/bin/env python3
"""Label why each dev task failed, from a Kaggle eval run's CSV + per-task traces + gold patches.

Inputs (from `scripts/kaggle_run.py output --slug <nb> --dir <dir>`):
    <dir>/our_eval.csv   one row per task (resolved, exit_code, tool_calls, seconds, error)
    <dir>/traces.zip     results/<agent>/traces/trace_<id>.json (ATIF) and, when saved,
                         results/<agent>/patches/<id>.patch
Gold patches come from data/tasks.jsonl.

Usage:
    python3 scripts/failure_analysis.py kaggle_out/rich kaggle_out/fastapi --out docs/failure_analysis_<date>.md

Labels (first rule that matches wins):
    PASS            resolved
    VERIFY_HUNG     exit 124: the patch made the tests hang
    TIMEOUT_NOEDIT  hit the time cap without editing any file
    NO_EDIT         finished without editing any file (gave up / looped / never found it)
    WRONG_FILE      edited files, none of them a gold (non-test) file
    BROKE_IMPORT    exit 2: tests could not even be collected
    EDIT_LOOP       3+ failed edit attempts on the right file
    WRONG_FIX       edited a gold file, tests still fail (semantics / wording / incomplete)
Each failure also records whether the agent ever *read* a gold file, to split
"never found it" from "found it, did not fix it".
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDIT_TOOLS = {'edit_file', 'write_file', 'replace', 'str_replace', 'create_file'}
READ_TOOLS = {'read_file', 'view_file', 'open_file'}
FAIL_MARKERS = ('error', 'not found', 'no match', 'failed', 'could not', 'does not exist')
TIME_CAP_S = 360  # eval_config max_time_minutes 6


def gold_files(patch: str) -> list[str]:
    files = re.findall(r'^\+\+\+ b/(\S+)', patch, flags=re.M)
    return [f for f in files if not re.search(r'(^|/)(tests?|testing)/|test_[^/]*\.py$|conftest\.py$', f)]


def norm(path: str) -> str:
    path = path.strip().strip('"\'')
    for prefix in ('/workspace/', './', 'a/', 'b/'):
        if path.startswith(prefix):
            path = path[len(prefix):]
    return path


def iter_tool_calls(traj: dict, with_extra: bool = False):
    """Yield (function_name, arguments, observation_text[, extra]) over the trajectory and any sub-agent
    trajectories. `extra` carries the harness's author (agent name) and elapsed_s since task start."""
    for step in traj.get('steps') or []:
        obs = step.get('observation') or {}
        obs_text = json.dumps(obs)[:4000] if obs else ''
        for tc in step.get('tool_calls') or []:
            row = (tc.get('function_name', ''), tc.get('arguments') or {}, obs_text)
            yield row + (tc.get('extra') or {},) if with_extra else row
    for sub in traj.get('subagent_trajectories') or []:
        yield from iter_tool_calls(sub, with_extra)


def path_args(args: dict) -> list[str]:
    out = []
    for k, v in args.items():
        if isinstance(v, str) and k in ('path', 'filepath', 'file_path', 'filename', 'file', 'target_file'):
            out.append(norm(v))
    return out


def patch_files(patch: str) -> list[str]:
    return [norm(f) for f in re.findall(r'^\+\+\+ b/(\S+)', patch or '', flags=re.M)]


def trace_facts(traj: dict, gold: list[str]) -> dict:
    calls = list(iter_tool_calls(traj))
    names = [c[0] for c in calls]
    read, edited, failed_edits, cmds = set(), set(), Counter(), []
    for name, args, obs in calls:
        paths = path_args(args)
        if name in READ_TOOLS:
            read.update(paths)
        if name in EDIT_TOOLS:
            edited.update(paths)
            if any(m in obs.lower() for m in FAIL_MARKERS):
                for p in paths:
                    failed_edits[p] += 1
        if name == 'run_command':
            cmd = str(args.get('command') or args.get('cmd') or '')
            cmds.append(cmd)
            # grep/cat/sed hits on a gold file count as "seen"
            for g in gold:
                if g in cmd:
                    read.add(g)
    sig = Counter(json.dumps([n, a], sort_keys=True, default=str) for n, a, _ in calls)
    # Seconds until the first source edit (non-test, outside /tmp), and seconds spent in sub-agents.
    first_edit_s, sub_s, last = None, 0.0, 0.0
    for name, args, _, extra in iter_tool_calls(traj, with_extra=True):
        t = float(extra.get('elapsed_s') or last)
        if extra.get('author') and extra.get('author') != (traj.get('agent') or {}).get('name') and extra['author'] != 'swe_coder':
            sub_s += max(t - last, 0)
        last = t
        if first_edit_s is None and name in EDIT_TOOLS and any(
                not p.startswith('/tmp') and not re.search(r'test|repro', p) for p in path_args(args)):
            first_edit_s = round(t)
    return dict(n_calls=len(calls), names=Counter(names), read=read, edited=edited,
                failed_edits=failed_edits, max_repeat=max(sig.values(), default=0),
                submitted='submit_patch' in names, cmds=cmds,
                first_edit_s=first_edit_s, sub_s=round(sub_s))


def label(row: dict, gold: list[str], facts: dict, agent_files: list[str]) -> str:
    if str(row.get('resolved')).lower() == 'true':
        return 'PASS'
    code = str(row.get('exit_code'))
    if code == '124':
        return 'VERIFY_HUNG'
    touched = set(agent_files) or facts['edited']
    secs = float(row.get('seconds') or row.get('wall_s') or 0)
    if not touched:
        return 'TIMEOUT_NOEDIT' if secs >= TIME_CAP_S - 5 else 'NO_EDIT'
    if not touched & set(gold):
        return 'WRONG_FILE'
    if code == '2':
        return 'BROKE_IMPORT'
    if any(facts['failed_edits'].get(g, 0) >= 3 for g in gold):
        return 'EDIT_LOOP'
    return 'WRONG_FIX'


def load_run(run_dir: Path):
    rows = list(csv.DictReader(open(run_dir / 'our_eval.csv')))
    traces, patches = {}, {}
    zpath = run_dir / 'traces.zip'
    if zpath.exists():
        with zipfile.ZipFile(zpath) as z:
            for n in z.namelist():
                m = re.search(r'trace_(.+)\.json$', n)
                if m:
                    traces[m.group(1)] = json.loads(z.read(n))
                m = re.search(r'patches/(.+)\.patch$', n)
                if m:
                    patches[m.group(1)] = z.read(n).decode('utf-8', 'replace')
    return rows, traces, patches


def analyse(run_dirs: list[Path], tasks_path: Path) -> list[dict]:
    tasks = {json.loads(l)['instance_id']: json.loads(l) for l in open(tasks_path)}
    out = []
    for d in run_dirs:
        rows, traces, patches = load_run(d)
        for row in rows:
            tid = row['id']
            gold = gold_files(tasks[tid]['patch'])
            facts = trace_facts(traces.get(tid, {}), gold)
            agent_files = patch_files(patches.get(tid, ''))
            lab = label(row, gold, facts, agent_files)
            out.append(dict(
                id=tid, repo=tid.split('_')[0], label=lab,
                read_gold=bool(facts['read'] & set(gold)),
                edited=sorted(set(agent_files) or facts['edited'])[:4], gold=gold[:4],
                calls=facts['n_calls'] or row.get('tool_calls'), max_repeat=facts['max_repeat'],
                seconds=row.get('seconds'), exit_code=row.get('exit_code'),
                have_trace=tid in traces, first_edit_s=facts['first_edit_s'], sub_s=facts['sub_s'], error=(row.get('error') or '')[:120],
            ))
    return out


def report(results: list[dict]) -> str:
    lines = ['# Failure analysis', '']
    by_repo = Counter((r['repo'], r['label']) for r in results)
    labels = [l for l, _ in Counter(r['label'] for r in results).most_common()]
    repos = sorted({r['repo'] for r in results})
    lines.append('| label | ' + ' | '.join(repos) + ' | total |')
    lines.append('|---' * (len(repos) + 2) + '|')
    for l in labels:
        cells = [str(by_repo[(rp, l)]) for rp in repos]
        lines.append(f'| {l} | ' + ' | '.join(cells) + f' | {sum(by_repo[(rp, l)] for rp in repos)} |')
    fails = [r for r in results if r['label'] != 'PASS']
    seen = sum(r['read_gold'] for r in fails)
    lines += ['', f'Failures: {len(fails)}/{len(results)}. Of these, the agent read or grepped a gold file in '
              f'{seen} ({seen * 100 // max(len(fails), 1)}%): "found it, did not fix it" vs "never found it".', '',
              '| id | label | read gold | edited | gold | calls | max repeat | s | exit |', '|---|---|---|---|---|---|---|---|---|']
    for r in sorted(results, key=lambda r: (r['label'], r['id'])):
        lines.append(f"| {r['id']} | {r['label']} | {'y' if r['read_gold'] else 'n'} | {', '.join(r['edited'])} | "
                     f"{', '.join(r['gold'])} | {r['calls']} | {r['max_repeat']} | {r['seconds']} | {r['exit_code']} |")
    return '\n'.join(lines) + '\n'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('runs', nargs='+', type=Path)
    ap.add_argument('--tasks', type=Path, default=ROOT / 'data' / 'tasks.jsonl')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    text = report(analyse(a.runs, a.tasks))
    if a.out:
        a.out.write_text(text)
        print('wrote', a.out)
    else:
        print(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
