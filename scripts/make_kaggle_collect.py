#!/usr/bin/env python3
"""Build a one-cell Kaggle notebook that collects hinted training trajectories with the official harness.

Each dev task is run with the gold patch appended to the problem statement as a hint
(SWE-RL style hint-then-drop). Every LLM call (messages, tools, response) is recorded via a wrapper around
ADK's LiteLLMClient.acompletion, so the training data is in exactly the format vLLM receives at scoring time.
The hint is stripped later by scripts/build_sft.py; only runs whose patch passes (or matches gold) are kept.

Usage:
    python3 scripts/make_kaggle_collect.py --zip dist/top15/submission.zip --repos rich,requests,httpx \
        --out scratch/collect_a.txt [--max-minutes 6]
"""
from __future__ import annotations

import argparse
import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent

BODY = r'''
# === Collect hinted trajectories ===
import dataclasses, gzip, json, asyncio, concurrent.futures
import pandas as pd
from swegemma.models import load_tasks
WORKING_DIR = Path('/kaggle/working'); WORKING_DIR.mkdir(parents=True, exist_ok=True)
TASKS_PATH = DATA_DIR / 'tasks.jsonl'
tasks = load_tasks(TASKS_PATH)
AGENT_DIR = WORKING_DIR / 'agent'
shutil.rmtree(AGENT_DIR, ignore_errors=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode(ZIP_B64))).extractall(AGENT_DIR)

HINT_TMPL = ('\n\n<reference_fix>\n{patch}\n</reference_fix>\n'
             'The reference fix above is known to be correct. Work exactly as you normally would '
             '(locate, read, reproduce, edit, test, submit) and arrive at an equivalent change. '
             'Never mention or quote the reference fix.')

import litellm, torch
from adk_submission import VllmConfig, VllmServer, discover_adapters
from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS
from swegemma.models.discovery import validate_single_declared_model
litellm.drop_params = True
TARGET_MODEL_NAME = 'gemma-4-31b-it-qat-w4a16-ct'
declared_model = validate_single_declared_model(AGENT_DIR)
adapters = discover_adapters(str(AGENT_DIR), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
vllm_cfg = VllmConfig(
    model=str(MODEL_PATH), port=8000, host='127.0.0.1',
    tool_call_parser='gemma4', reasoning_parser='gemma4',
    default_chat_template_kwargs={'enable_thinking': True},
    max_model_len=32768, dtype='bfloat16',
    gpu_memory_utilization=0.90, enable_auto_tool_choice=True,
    enable_lora=True, max_loras=8, max_lora_rank=128,
    tensor_parallel_size=4, startup_timeout=60 * 20,
)
server_instance = VllmServer(vllm_cfg, adapter_manifest=adapters)
server_instance.start()
models = server_instance.create_model_registry(aliases=[declared_model, TARGET_MODEL_NAME], model_prefix='openai/', api_key='EMPTY')

# Record every LLM call made by any agent (coder and analyzer).
import google.adk.models.lite_llm as _ll
CURRENT = {'task': None}
TRACE_DIR = WORKING_DIR / 'traces'; TRACE_DIR.mkdir(exist_ok=True)
_orig = _ll.LiteLLMClient.acompletion
def _jsonable(x):
    try:
        return json.loads(json.dumps(x, default=lambda o: o.model_dump() if hasattr(o, 'model_dump') else str(o)))
    except Exception:
        return str(x)
async def _rec(self, model, messages, tools, **kwargs):
    resp = await _orig(self, model=model, messages=messages, tools=tools, **kwargs)
    try:
        msg = resp.choices[0].message
        out = msg.model_dump() if hasattr(msg, 'model_dump') else _jsonable(msg)
        rec = dict(task=CURRENT['task'], model=model, messages=_jsonable(messages), tools=_jsonable(tools),
                   response=out, finish=getattr(resp.choices[0], 'finish_reason', None),
                   usage=_jsonable(getattr(resp, 'usage', None)),
                   params={k: _jsonable(v) for k, v in kwargs.items() if k not in ('api_key',)})
        with gzip.open(TRACE_DIR / f"{CURRENT['task']}.jsonl.gz", 'at') as fh:
            fh.write(json.dumps(rec) + '\n')
    except Exception as e:
        print('TRACE ERROR', type(e).__name__, e)
    return resp
_ll.LiteLLMClient.acompletion = _rec

from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps._configs import EventsCompactionConfig
from swegemma.config import EvalConfig, build_submission_limits
from swegemma.evaluate import Evaluator
def run_sync(fn, *a, **k):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(fn(*a, **k))).result()
    return asyncio.run(fn(*a, **k))

limits, gen_constraints = build_submission_limits()
eval_config = EvalConfig(
    tasks_path=TASKS_PATH, snapshots_dir=DATA_DIR / 'snapshots', results_dir=WORKING_DIR / 'results',
    submission_dir=AGENT_DIR, models=models, sandbox='subprocess',
    timeout_seconds=None, max_time_minutes=MAX_MINUTES, max_tool_calls=None, max_turns=None,
    limits=limits, generation_constraints=gen_constraints, adapter_manifest=adapters,
    context_cache_config=ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10),
    events_compaction_config=EventsCompactionConfig(compaction_interval=15, overlap_size=2, token_threshold=14336, event_retention_size=5),
    graph_dir=str(DATA_DIR / 'graphs'), embeddings_dir=str(DATA_DIR / 'embeddings'), wheels_dir=DATA_DIR / 'wheels', verbose=False,
)
evaluator = Evaluator(eval_config)
picked = [t for t in tasks if t.repo.split('/')[-1] in REPOS and t.patch]
print('collecting', len(picked), 'tasks', flush=True)
rows, t0 = [], time.time()
for idx, task in enumerate(picked, 1):
    if time.time() - t0 > STOP_AFTER_H * 3600:
        print('STOP: session time budget reached'); break
    hinted = dataclasses.replace(task, problem_statement=task.problem_statement + HINT_TMPL.format(patch=task.patch))
    CURRENT['task'] = task.instance_id
    t1 = time.time()
    try:
        r = run_sync(evaluator.evaluate_task, task=hinted, task_index=idx, total_tasks=len(picked))
        row = dict(id=task.instance_id, resolved=bool(r.resolved), patch=r.agent_patch or '', tool_calls=r.tool_calls,
                   seconds=round(r.duration_seconds), exit_code=r.test_exit_code)
    except Exception as e:
        row = dict(id=task.instance_id, resolved=False, patch='', tool_calls=None, seconds=None, exit_code=f'CRASH {type(e).__name__}: {e}'[:300])
    row['wall_s'] = round(time.time() - t1)
    rows.append(row)
    print('RESULT', {k: v for k, v in row.items() if k != 'patch'}, flush=True)
    with open(WORKING_DIR / 'collect_results.jsonl', 'a') as fh:
        fh.write(json.dumps(row) + '\n')
df = pd.DataFrame(rows)
print('SUMMARY resolved', int(df.resolved.sum()), '/', len(df), '| empty', int((df.patch == '').sum()), '| avg wall', df.wall_s.mean().round(0))
print(f'total {(time.time() - t0) / 3600:.2f} h')
'''


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--zip', required=True)
    ap.add_argument('--repos', required=True, help='comma list of repo names, e.g. rich,requests,httpx')
    ap.add_argument('--max-minutes', type=float, default=6.0, help='per-task cap (harness max_time_minutes)')
    ap.add_argument('--stop-after-h', type=float, default=10.5, help='stop starting new tasks after this many hours')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    head = ''.join((HERE / 'kaggle_full_setup.tmpl').read_text().splitlines(keepends=True)[:48])
    b64 = base64.b64encode(Path(a.zip).read_bytes()).decode()
    cfg = (f"ZIP_B64 = '{b64}'\nREPOS = {set(a.repos.split(','))!r}\n"
           f"MAX_MINUTES = {a.max_minutes}\nSTOP_AFTER_H = {a.stop_after_h}\n")
    Path(a.out).write_text(head + cfg + BODY)
    print('wrote', a.out, len(head + cfg + BODY), 'chars')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
