#!/usr/bin/env python3
"""Turn hinted harness traces (from make_kaggle_collect.py) into SFT conversations.

Input:  a directory with traces/<task>.jsonl.gz (one record per LLM call) and collect_results.jsonl,
        plus data/tasks.jsonl for the gold patches.
Output: JSONL, one conversation per line: {"task", "agent", "messages", "tools"}.

Rules (hint-then-drop, rejection sampling):
  * keep a task only if the harness resolved it, or its patch edits the same files as gold and
    reproduces most of gold's changed lines (local test envs are broken for most fastapi tasks);
  * rebuild full conversations: a call whose messages extend an earlier call's messages + response
    supersedes it, so each maximal chain becomes one conversation (compaction starts a new chain);
  * strip the <reference_fix> hint from every message; drop a conversation if the model mentions it.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
from pathlib import Path

HINT_RE = re.compile(r"\n\n<reference_fix>\n.*?Never mention or quote the reference fix\.", re.S)
LEAK_RE = re.compile(r"reference[ _]fix|reference_fix|the hint", re.I)


def changed_lines(patch: str) -> tuple[set[str], set[str]]:
    files, lines = set(), set()
    for ln in patch.splitlines():
        if ln.startswith('+++ b/'):
            files.add(ln[6:].strip())
        elif ln[:1] in '+-' and not ln.startswith(('+++', '---')):
            body = ln[1:].strip()
            if body:
                lines.add(ln[0] + body)
    return files, lines


def matches_gold(agent_patch: str, gold: str, min_recall: float = 0.8) -> bool:
    af, al = changed_lines(agent_patch)
    gf, gl = changed_lines(gold)
    gf = {f for f in gf if '/tests/' not in f and not f.startswith('tests/')}
    if not al or not gf or not gf <= af:
        return False
    return len(gl & al) / max(1, len(gl)) >= min_recall


def _strip(obj):
    if isinstance(obj, str):
        return HINT_RE.sub('', obj)
    if isinstance(obj, list):
        return [_strip(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _strip(v) for k, v in obj.items()}
    return obj


def _assistant(resp: dict) -> dict:
    msg = {'role': 'assistant', 'content': resp.get('content')}
    if resp.get('tool_calls'):
        msg['tool_calls'] = resp['tool_calls']
    if resp.get('reasoning_content'):
        msg['reasoning_content'] = resp['reasoning_content']
    return msg


def _key(m: dict) -> str:
    return json.dumps({k: m.get(k) for k in ('role', 'content', 'tool_calls', 'tool_call_id')}, sort_keys=True, default=str)


def conversations(records: list[dict]) -> list[dict]:
    """Full conversations = maximal chains of calls (each call's messages + its response)."""
    full = [(r, r['messages'] + [_assistant(r['response'])]) for r in records]
    keys = [[_key(m) for m in conv] for _, conv in full]
    out = []
    for i, (r, conv) in enumerate(full):
        superseded = any(
            j != i and len(keys[j]) > len(keys[i]) and keys[j][:len(keys[i])] == keys[i] and full[j][0]['model'] == r['model']
            for j in range(len(full)))
        if not superseded:
            out.append({'agent': r['messages'][0].get('content', '')[:60] if r['messages'] else '', 'model': r['model'],
                        'messages': conv, 'tools': r.get('tools')})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('collect_dir', help='Kaggle output dir with traces/ and collect_results.jsonl')
    ap.add_argument('--tasks', default='data/tasks.jsonl')
    ap.add_argument('--out', required=True)
    ap.add_argument('--min-recall', type=float, default=0.8)
    a = ap.parse_args()
    gold = {json.loads(l)['instance_id']: json.loads(l).get('patch', '') for l in open(a.tasks)}
    root = Path(a.collect_dir)
    results = [json.loads(l) for l in open(root / 'collect_results.jsonl')]
    kept_tasks, n_conv, n_leak = 0, 0, 0
    with open(a.out, 'w') as out:
        for row in results:
            ok = row.get('resolved') or matches_gold(row.get('patch', ''), gold.get(row['id'], ''), a.min_recall)
            tr = root / 'traces' / f"{row['id']}.jsonl.gz"
            if not ok or not tr.exists():
                continue
            records = [json.loads(l) for l in gzip.open(tr, 'rt')]
            convs = conversations(records)
            kept_tasks += 1
            for c in convs:
                c = _strip(c)
                said = json.dumps([m for m in c['messages'] if m.get('role') == 'assistant'])
                if LEAK_RE.search(said):
                    n_leak += 1
                    continue
                c['task'] = row['id']
                out.write(json.dumps(c) + '\n')
                n_conv += 1
    print(f'tasks kept {kept_tasks}/{len(results)} | conversations {n_conv} | dropped for hint leak {n_leak}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
