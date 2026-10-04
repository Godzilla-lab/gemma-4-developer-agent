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
