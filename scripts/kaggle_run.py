#!/usr/bin/env python3
"""Push a one-cell notebook to Kaggle, run it on 4xL4, and read its log, via the v1 REST API.

Auth: the request must carry a Kaggle API token (this repo's cloud environment injects
`Authorization: Bearer <token>` for *.kaggle.com; elsewhere set KAGGLE_API_TOKEN).

Usage:
    python3 scripts/kaggle_run.py push  --cell kaggle_full_test.txt --slug gemma-agent-eval
    python3 scripts/kaggle_run.py status --slug gemma-agent-eval
    python3 scripts/kaggle_run.py log    --slug gemma-agent-eval [--grep RESULT]
    python3 scripts/kaggle_run.py wait   --slug gemma-agent-eval [--poll 300]

The notebook is private, GPU L4x4 (`machineShape: NvidiaL4`), internet off, with the three
competition inputs attached, matching the organizers' starter notebook.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = 'https://www.kaggle.com/api/v1'
USER = os.environ.get('KAGGLE_USERNAME', 'godzilla1215')
SOURCES = dict(
    competitionDataSources=['gemma-4-developer-agent'],
    datasetDataSources=['metric/gemma-4-developer-agent-wheelhouse'],
    modelDataSources=['google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2'],
)
# The organizers' starter notebook image (Python 3.12). Newer Kaggle images are Python 3.13, which the
# cp312 wheelhouse cannot install into ("not a supported wheel on this platform").
DOCKER_IMAGE = 'gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461'


def call(path: str, body: dict | None = None, raw: bool = False):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, headers={'Content-Type': 'application/json'})
    tok = os.environ.get('KAGGLE_API_TOKEN')
    if tok:
        req.add_header('Authorization', f'Bearer {tok}')
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            payload = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f'HTTP {e.code} {path}: {e.read()[:500]!r}')
    return payload if raw else json.loads(payload)


def notebook_json(cell_text: str) -> str:
    nb = {
        'cells': [{'cell_type': 'code', 'metadata': {}, 'source': cell_text, 'outputs': [], 'execution_count': None}],
        'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'},
                     'language_info': {'name': 'python'}},
        'nbformat': 4, 'nbformat_minor': 5,
    }
    return json.dumps(nb)


def push(args) -> None:
    text = open(args.cell).read()
    body = dict(
        slug=f'{USER}/{args.slug}', newTitle=args.title or args.slug,
        text=notebook_json(text), language='python', kernelType='notebook',
        isPrivate=True, enableGpu=True, enableTpu=False, enableInternet=False,
        machineShape='NvidiaL4', dockerImagePinningType='original', dockerImage=DOCKER_IMAGE,
        categoryIds=[], kernelDataSources=[], **SOURCES,
    )
    res = call('/kernels/push', body)
    print(json.dumps(res, indent=1)[:800])


def status(args) -> dict:
    res = call(f'/kernels/status?userName={USER}&kernelSlug={args.slug}')
    print(res)
    return res


def log(args) -> str:
    res = call(f'/kernels/output?userName={USER}&kernelSlug={args.slug}')
    text = ''
    for entry in json.loads(res.get('log') or '[]'):
        text += entry.get('data', '')
    if args.grep:
        text = '\n'.join(l for l in text.splitlines() if args.grep in l)
    print(text[-args.tail:] if args.tail else text)
    return text


def output(args) -> None:
    """Download the notebook's output files (e.g. our_eval.csv, traces.zip) into --dir."""
    res = call(f'/kernels/output?userName={USER}&kernelSlug={args.slug}')
    os.makedirs(args.dir, exist_ok=True)
    for f in res.get('files') or []:
        name, url = f.get('fileName') or f.get('name'), f.get('url')
        if not url or (args.only and args.only not in name):
            continue
        dest = os.path.join(args.dir, os.path.basename(name))
        urllib.request.urlretrieve(url, dest)
        print('saved', dest, os.path.getsize(dest))


def wait(args) -> None:
    while True:
        res = call(f'/kernels/status?userName={USER}&kernelSlug={args.slug}')
        st = res.get('status')
        print(time.strftime('%H:%M:%S'), st, res.get('failureMessage') or '')
        if st in ('complete', 'error', 'cancelAcknowledged'):
            return
        time.sleep(args.poll)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('push'); p.add_argument('--cell', required=True); p.add_argument('--slug', required=True); p.add_argument('--title')
    o = sub.add_parser('output'); o.add_argument('--slug', required=True); o.add_argument('--dir', default='kaggle_out'); o.add_argument('--only')
    for name in ('status', 'log', 'wait'):
        q = sub.add_parser(name); q.add_argument('--slug', required=True)
        if name == 'log':
            q.add_argument('--grep'); q.add_argument('--tail', type=int, default=0)
        if name == 'wait':
            q.add_argument('--poll', type=int, default=300)
    args = ap.parse_args()
    {'push': push, 'status': status, 'log': log, 'wait': wait, 'output': output}[args.cmd](args)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
