# 11 · What the rules allow for fine-tuning (2026-10-04, from the official Rules page)

- LoRA adapters are part of the submission format (HARNESS_README §3.4): `adapters/<name>/adapter_config.json` +
  `adapter_model.safetensors`, `adapter: <name>` per LlmAgent, rank <= 128, <= 8 adapters, total zip < 3 GiB.
- Rules 2.6 External data and tools: allowed if publicly available / reasonably accessible at minimal cost
  ("a small subscription charge ... such as Gemini Advanced" is given as acceptable). So external repos, public
  SWE datasets (SWE-Gym, SWE-smith, R2E-Gym, nebius SWE-rebench) and a paid teacher API are allowed in principle.
- Rules 2.4: Competition Data may be used for any purpose -> the 129 dev tasks + gold patches can be training data.
- Rules 2.5 / 2.8 winner obligations: Apache-2.0 / OSI license on the submission AND training code; reproducible
  write-up (architecture, data, hyper-parameters, compute). Data or models with an incompatible license are exempt
  from the open-source grant, but provider terms still apply.
- Teacher choice (our judgement, not a rule): Gemini and Claude API terms restrict using outputs to train competing
  models; an open-weight teacher with a permissive license (Apache/MIT) avoids that question and keeps the
  pipeline reproducible for the write-up. Gemma itself (self-distillation with rejection sampling + hint-then-drop)
  is the zero-risk fallback.
- 3.5d/3.6a: no private sharing of code or data outside the team; public forum/notebook sharing only. Teams up to 5,
  mergers allowed if combined submission count fits.
- 3.4b: no hand labelling of test data (irrelevant: hidden tasks are never seen).

## Adapter format the scorer expects (from competition sample_submission, Kaggle smoke test 2026-10-04)
- sample_submission ships `adapters/main_lora` and `adapters/tool_lora` (PEFT LORA, task_type CAUSAL_LM,
  base_model_name_or_path `google/gemma-4-31b-it-qat-w4a16-ct`, r 4, alpha 8, target q_proj/o_proj, layer 0 only).
- Key layout: `base_model.model.model.language_model.layers.{N}.self_attn.{q_proj,o_proj}.lora_{A,B}.weight`,
  bf16. Shapes: q_proj A (r, 5376), B (8192, r); o_proj A (r, 8192), B (5376, r) -> hidden 5376, q dim 8192.
- lora_B is all zeros in the sample (no-op adapter), so the sample alone cannot show whether adapters take effect.
  train_lora.py must save with `--key-prefix base_model.model.model.language_model.`.

## Smoke test result (Kaggle 4xL4, wheelhouse v28 vLLM 0.19.1, 2026-10-05): adapters have NO effect
- Setup: the sample adapter (layer 0, q_proj/o_proj, r 4, alpha 8) with every lora_A and lora_B replaced by
  N(0, 0.2) noise, discovered by `discover_adapters` and served by the harness's own `VllmServer`.
  Expected delta on o_proj alone is order 10 per hidden unit at layer 0, which should wreck the output.
- vLLM lists `loud_lora` as a served model and routes requests to it (decode slows 39.1 -> 34.1 tok/s, so the
  LoRA kernels run), but at temperature 0 the text and top logprobs are identical to the base model
  ("2, 3, 5, ... 29", every logprob ~0). RESULT: IDENTICAL.
- Same symptom as forum 743508 (LoRA weights reset through the YOCO alias of the decoder layers); staff said it
  was fixed in wheelhouse v23, but it reproduces on v28 here.
- Consequence: a LoRA adapter would score exactly like the base model unless the private scorer uses a different
  vLLM build. Do not spend GPU money on training until this is fixed and re-verified. Repro:
  scripts/kaggle_lora_smoke.txt (kernel godzilla1215/gemma-lora-smoke v4).
