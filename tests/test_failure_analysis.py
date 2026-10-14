import csv
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import failure_analysis as fa  # noqa: E402

GOLD = '--- a/rich/cells.py\n+++ b/rich/cells.py\n@@ -1 +1 @@\n-x\n+y\n--- a/tests/test_cells.py\n+++ b/tests/test_cells.py\n'


def traj(*calls):
    return {'steps': [{'source': 'agent', 'tool_calls': [{'function_name': n, 'arguments': a}],
                       'observation': {'results': [{'content': o}]}} for n, a, o in calls]}


def make_run(tmp_path, rows, traces):
    d = tmp_path / 'run'
    d.mkdir()
    with open(d / 'our_eval.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with zipfile.ZipFile(d / 'traces.zip', 'w') as z:
        for tid, t in traces.items():
            z.writestr(f'a/traces/trace_{tid}.json', json.dumps(t))
    tasks = tmp_path / 'tasks.jsonl'
    tasks.write_text('\n'.join(json.dumps({'instance_id': r['id'], 'patch': GOLD}) for r in rows))
    return d, tasks


def test_gold_files_skip_tests():
    assert fa.gold_files(GOLD) == ['rich/cells.py']


def test_labels(tmp_path):
    rows = [
        dict(id='rich_1', resolved='True', exit_code='0', seconds='50', tool_calls='5', error=''),
        dict(id='rich_2', resolved='False', exit_code='1', seconds='90', tool_calls='9', error=''),
        dict(id='rich_3', resolved='False', exit_code='1', seconds='90', tool_calls='9', error=''),
        dict(id='rich_4', resolved='False', exit_code='-1', seconds='358', tool_calls='40', error=''),
    ]
    traces = {
        'rich_2': traj(('read_file', {'path': '/workspace/rich/cells.py'}, 'ok'),
                       ('edit_file', {'path': 'rich/cells.py'}, 'ok')),
        'rich_3': traj(('edit_file', {'path': 'rich/console.py'}, 'ok')),
        'rich_4': traj(('run_command', {'command': 'grep -n foo rich/cells.py'}, 'x')),
    }
    d, tasks = make_run(tmp_path, rows, traces)
    res = {r['id']: r for r in fa.analyse([d], tasks)}
    assert res['rich_1']['label'] == 'PASS'
    assert res['rich_2']['label'] == 'WRONG_FIX' and res['rich_2']['read_gold']
    assert res['rich_3']['label'] == 'WRONG_FILE' and not res['rich_3']['read_gold']
    assert res['rich_4']['label'] == 'TIMEOUT_NOEDIT' and res['rich_4']['read_gold']
    assert 'WRONG_FILE' in fa.report(list(res.values()))
