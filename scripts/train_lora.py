#!/usr/bin/env python3
"""QLoRA SFT of Gemma 4 31B on harness trajectories (built by build_sft.py). Runs on one 80 GB GPU.

Every conversation is rendered with the model's own chat template (same template vLLM uses at scoring
time); loss is applied only to assistant turns. The adapter is saved in PEFT format, then renamed to the
key layout of the competition's sample adapter (--key-prefix) so the scorer's vLLM loads it.

    python3 train_lora.py --model <dir of gemma-4-31b-it-qat-q4_0-unquantized> --data sft.jsonl \
        --out adapters/coder_lora [--dry-run] [--rank 16] [--epochs 2] [--max-len 24576]

--dry-run only tokenizes: prints token counts and the masked fraction, and writes no weights. Run it on the
cheapest instance (or CPU) before paying for the GPU hours.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path


def norm_messages(messages):
    """OpenAI-style messages -> what HF chat templates expect (tool-call arguments as dicts)."""
    out = []
    for m in messages:
        m = {k: v for k, v in m.items() if v is not None and k != 'reasoning_content'}
        if m.get('tool_calls'):
            calls = []
            for c in m['tool_calls']:
                fn = dict(c.get('function', {}))
                if isinstance(fn.get('arguments'), str):
                    try:
                        fn['arguments'] = json.loads(fn['arguments'])
                    except json.JSONDecodeError:
                        pass
                calls.append({'id': c.get('id'), 'type': 'function', 'function': fn})
            m['tool_calls'] = calls
        if isinstance(m.get('content'), list):
            m['content'] = ''.join(p.get('text', '') for p in m['content'] if isinstance(p, dict))
        out.append(m)
    return out


def encode(tok, conv, max_len):
    """input_ids + labels with loss only on assistant turns (prefix-diff rendering)."""
    msgs = norm_messages(conv['messages'])
    tools = conv.get('tools') or None
    ids, labels, prev = [], [], ''
    for i, m in enumerate(msgs):
        if m['role'] != 'assistant':
            continue
        before = tok.apply_chat_template(msgs[:i], tools=tools, tokenize=False, add_generation_prompt=True)
        upto = tok.apply_chat_template(msgs[:i + 1], tools=tools, tokenize=False)
        if not before.startswith(prev) or not upto.startswith(before):
            return None  # template is not prefix-stable here; skip rather than mis-mask
        ctx = tok(before[len(prev):], add_special_tokens=not prev)['input_ids']
        ans = tok(upto[len(before):], add_special_tokens=False)['input_ids']
        ids += ctx + ans
        labels += [-100] * len(ctx) + ans
        prev = upto
    if not ids or len(ids) > max_len:
        return None
    return {'input_ids': ids, 'labels': labels}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--rank', type=int, default=16)
    ap.add_argument('--alpha', type=int, default=32)
    ap.add_argument('--lr', type=float, default=1e-4)
    ap.add_argument('--epochs', type=float, default=2)
    ap.add_argument('--grad-accum', type=int, default=8)
    ap.add_argument('--max-len', type=int, default=24576)
    ap.add_argument('--key-prefix', default='', help='rename PEFT keys to this layout, e.g. "base_model.model.model.language_model."')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)
    convs = [json.loads(l) for l in open(a.data)]
    data = [e for e in (encode(tok, c, a.max_len) for c in convs) if e]
    n_tok = sum(len(e['input_ids']) for e in data)
    n_lab = sum(sum(1 for x in e['labels'] if x != -100) for e in data)
    print(f'conversations {len(convs)} -> usable {len(data)} | tokens {n_tok:,} | trained tokens {n_lab:,} '
          f'({n_lab / max(1, n_tok):.1%}) | max len {max((len(e["input_ids"]) for e in data), default=0)}')
    if a.dry_run or not data:
        return 0

    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForImageTextToText, BitsAndBytesConfig
    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_use_double_quant=True,
                             bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForImageTextToText.from_pretrained(a.model, quantization_config=bnb, torch_dtype=torch.bfloat16,
                                                        device_map={'': 0}, attn_implementation='sdpa')
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    lcfg = LoraConfig(r=a.rank, lora_alpha=a.alpha, lora_dropout=0.05, bias='none',
                      target_modules=r'.*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)')
    model = get_peft_model(model, lcfg)
    model.print_trainable_parameters()
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
    steps = math.ceil(len(data) * a.epochs / a.grad_accum)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / max(1, steps // 10)) * max(0.0, 1 - s / steps))
    model.train()
    order, t0, step = [], time.time(), 0
    for ep in range(math.ceil(a.epochs)):
        o = list(range(len(data))); random.Random(ep).shuffle(o); order += o
    order = order[:int(len(data) * a.epochs)]
    for i, idx in enumerate(order):
        e = data[idx]
        ids = torch.tensor([e['input_ids']], device=0)
        lab = torch.tensor([e['labels']], device=0)
        loss = model(input_ids=ids, labels=lab).loss / a.grad_accum
        loss.backward()
        if (i + 1) % a.grad_accum == 0 or i + 1 == len(order):
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad(); step += 1
            print(f'step {step}/{steps} loss {loss.item() * a.grad_accum:.4f} lr {sched.get_last_lr()[0]:.2e} '
                  f'elapsed {(time.time() - t0) / 60:.1f} min', flush=True)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out)
    if a.key_prefix:
        from safetensors.torch import load_file, save_file
        f = out / 'adapter_model.safetensors'
        sd = load_file(f)
        renamed = {}
        for k, v in sd.items():
            tail = k[k.index('layers.'):] if 'layers.' in k else k
            renamed[a.key_prefix + tail] = v
        save_file(renamed, f)
        print('renamed keys, example:', next(iter(renamed)))
    print('saved', out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
