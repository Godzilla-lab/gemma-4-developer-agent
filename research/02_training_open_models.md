# 02 — Post-training open models into SWE agents (SFT, RFT, RL, data)

Researched 2026-09-24. arxiv, huggingface, openreview, together.ai, nvidia docs, nebius and unsloth were blocked by the proxy, so most numbers come from GitHub READMEs or search-engine snippets of the papers. Each claim is tagged **[README]**, **[blog]** or **[snippet]**, and the URLs are listed in section 4. Any number tagged [snippet] should be checked against the PDF before we rely on it.

---

## 1. Recommended training plan for us

**Starting point.** Gemma 4 31B-it is already a strong agent. Vals AI reports **53.9% on SWE-bench Verified** [snippet, vals.ai]. The public leaderboard best is 0.12, so the gap is almost certainly not raw skill. It is more likely one of these: (a) the harness (our tool schema and the 32k context), (b) INT4 serving, or (c) private repos with no memorised knowledge. Most papers below start from weak bases like Qwen2.5-Coder-32B at about 7% and gain 15 to 33 points. For a base that is already strong, the realistic gain from SFT is *making the model use our scaffold well within 32k tokens*: valid gemma4 tool calls, short observations, reproduce-then-edit-then-test habits, and actually submitting a diff. The gain is not new knowledge. Expect single-digit to low-double-digit absolute points, not +30.

**Phase 0 (week 1): eval harness and adapter plumbing. Do this first, because it is the biggest risk.**
- Build a local replica of the grader: our agent → git diff → hidden tests, on the 129 dev tasks. Hold out about 60 tasks and never train on them. The rich/requests/httpx tasks are the closest proxy for "unseen repo".
- **Test a dummy LoRA end to end on the exact serving stack** (`gemma-4-31b-it-qat-w4a16-ct`, vLLM, `--enable-lora`, tool_call_parser gemma4, 4x L4). There are two known hazards:
  1. **vLLM issue #50059 (open)**: LoRA on a compressed-tensors W4A16 base with **rank-32 all-layer** adapters gave weak and *non-deterministic* output. Rank-8 adapters on the last 8 layers were fine. The root cause is the Punica shrink kernel's `split_k` atomic_add reduction. Fix PR #50278 is still under review and may end up opt-in via `VLLM_BATCH_INVARIANT` [README]. We should check whether the competition's vLLM version shows this and sweep rank (8/16/32/64) × coverage before training anything serious.
  2. Gemma 4 LoRA support in vLLM arrived via issue #39246 → PR #39291 (closed) [README]. The text-tower weights live under `model.language_model.*`, and vision/audio towers use `Gemma4ClippableLinear`. Bare `q_proj` targets can match those towers and break PEFT injection, so **use a full-path regex restricted to the language model's nn.Linear layers** [snippet].
- Pin the training chat template to the serving one. Gemma 4 uses `<|turn>role … <turn|>`, `<|tool_call>…<tool_call|>` and a `<|channel>thought` channel. The template was patched in July 2026 (stop tokens, parallel tool calls) [snippet]. If the template drifts between training and serving, SFT stops helping.

**Phase 1 (weeks 1–3): data. Environments first, trajectories second.**
- Environments: SWE-Gym (2.4k tasks, 11 repos) [README], R2E-Gym (8.1k problems, 13 repos) [README], SWE-smith (52k tasks, 250+ repo images) [README], SWE-rebench (21k+ tasks, 3.4k repos) [snippet]. These are all public, Python, Docker-based and SWE-bench-style, which matches the competition. Prefer many repos over many tasks per repo, because our hidden repos are private and unseen.
- Trajectories, with two routes:
  - **A. No teacher (safe under any rules ruling): rejection-sampling self-distillation.** Run *Gemma 4 31B itself* in *our* scaffold at T≈0.7–1.0, 4–8 rollouts per task, and keep resolved runs that fit in 32k. The literature supports this: SWE-Gym RFT (7B 7.0→10.0% Lite; 32B only 19.0→19.7%, limited by the Moatless scaffold) [snippet], Nebius RFT (+24.6 pass@1 on Qwen3-30B-A3B, though the trajectories came from a stronger model) [snippet], SWE-Master filtering [README]. With a ~50%-capable base, 1–2k tasks × 4 rollouts should yield roughly 1–2k successes. Generation on 1 H100 with INT4 vLLM is the bottleneck, so budget about 1–2 weeks of GPU time.
  - **B. Teacher/distilled data (pending the forum ruling):** public trajectory sets exist already: SWE-smith 5k (Claude 3.7) [snippet], Nebius 67k/32k resolved (Qwen3-Coder-480B, OpenHands) [snippet], Nemotron-SWE-v1 59k (Qwen3-Coder-480B, OpenHands) [snippet], R2E-Gym 3.3k (Claude 3.5) [snippet], SWE-Gym ~500 (GPT-4o/Claude) [README]. Using them requires rewriting their tool calls into our schema and truncating them to 32k. Treat this as distillation from an external LLM and do not ship it until the rules are clarified.
- Filtering rules drawn from the literature:
  - Keep only resolved runs.
  - Drop tasks solved by every rollout: SWE-smith found "easy" repeatedly-solved trajectories *hurt* [snippet], and SWE-Master drops all-pass and all-fail tasks [README].
  - Drop trajectories that hit max context, max steps or a timeout (DeepSWE "compact filtering") [snippet].
  - Mask the loss on turns whose tool call errored, as in SWE-Lego error masking (+3.8 points with curriculum) [snippet].
  - Order training easy→hard as a curriculum.
  - Dedupe per task (max 1–2 trajectories each).

**Phase 2 (weeks 3–6): SFT LoRA, one "main agent" adapter.**
- Recipe: LoRA on **all linear layers of the text tower**, rank 32–64 (≤128 allowed), LR roughly 10× the full-FT LR (about 1e-4 to 2e-4; SWE-Gym used 5e-4 at r=64 with Unsloth on 1 H100), 2–3 epochs (SWE-Gym/SWE-smith used 5, but our data is self-generated and small), sequence length 32k, assistant-only loss.
- Why LoRA is enough: SWE-Gym found LoRA *beat* full FT for its verifier (29.8 vs 27.2 Best@8) [snippet]. Thinking Machines ("LoRA Without Regret") found LoRA matches full FT for SFT when it is applied to all layers including the MLPs, the LR is about 10× higher, and rank is adequate [blog/snippet].
- Base weights to train against: a bf16 copy of Gemma-4-31B-it, ideally the *unquantized QAT* checkpoint if Google published one for 31B. Better still, **dequantize the served W4A16 weights to bf16 and train on those**, so the adapter learns against the exact weights it will be served with. That needs about 62 GB for the weights, which is tight on 80 GB at 32k tokens. The fallback is QLoRA (NF4) at about 17–20 GB. NF4 differs from the served int4, so re-validate on the vLLM stack. Community advice for QAT bases: train LoRA on the unquantized QAT base and do not re-quantize from Unsloth's 4-bit load; some suggest low rank (8–16) [snippet; single-author repos, weak evidence].
- Evaluate each checkpoint on the held-out dev tasks and in the real vLLM INT4 stack, not in HF bf16.

**Phase 3 (weeks 6–9, optional): cheap on-policy improvement.**
- Round 2 of RFT: sample with the SFT adapter, harvest new successes (especially on tasks the base failed), and retrain. This is simple, fits one GPU and needs no teacher.
- Full multi-turn RL (GRPO/RLOO, DeepSWE/SkyRL/rLLM style) is **probably out of budget**. DeepSWE used 64 H100 × 6 days for 23→42% [snippet]. Nemotron and SWE-Master RL added about 3–4 points on top of strong SFT (57.8→61.4) [snippet]. RL works well with LoRA, even at rank 1 [blog], but the cost is rollouts, not parameters. Only attempt it if we have ≥4 GPUs of rollout capacity. Otherwise spend the time on RFT round 2 and on a verifier/selector adapter.
- Extra adapters (we have 8 slots): a *patch verifier/ranker* adapter trained on success/failure labels from the same rollouts. SWE-Gym's verifier took 20.6→32% best-of-n [README]; R2E-Gym's hybrid verifier took 34.4→51% [README]. This only pays off if the runtime budget allows several attempts per task.

**Main risks.**
1. LoRA over the compressed-tensors INT4 base in vLLM is degraded or nondeterministic (#50059). We may have to cap rank or cover fewer layers.
2. Overfitting to fastapi/rich style. Hidden repos are private, so repo diversity in the training data is essential, and the 129 dev tasks should be used mostly for evaluation.
3. The chat-template or tool-format mismatch between training and serving.
4. Trajectories are longer than 32k. Truncating or filtering them biases the data toward easy tasks.
5. The rules ruling on distillation. Route A is safe; route B is not yet.
6. A strong base can regress after SFT on weaker or narrower data, so always A/B against the no-adapter baseline.

---

## 2. Per-paper notes

**SWE-Gym (Pan et al., ICML 2025)**
- Data: 2.4k real tasks from 11 Python repos, plus a 234-task Lite split [README].
- Method: SFT on **491 trajectories** (GPT-4o and Claude 3.5 Sonnet, OpenHands). Qwen2.5-Coder-32B gained about +14 points absolute, reaching **20.6%** on Verified [README/snippet].
- LoRA setup: Unsloth, 1 H100, r=64, LR 5e-4, 5 epochs, batch size 8 [snippet]. LoRA > full FT for the verifier (Best@8 29.8 vs 27.2) [snippet].
- Self-improvement RFT with Moatless (30 rollouts per task): 7B 7.0→9.0→10.0% Lite; 32B 19.0→19.7% then flat [snippet].
- Verifier best-of-n: 32% Verified / 26% Lite [README]. The authors say the bottleneck is compute, not dataset size [README].
- Transfer to us: this is the closest template for our plan. It shows a few hundred trajectories, LoRA and one GPU are enough for a double-digit gain on a weak base.

**SWE-smith (Yang et al., 2025) and SWE-agent-LM-32B**
- Data: synthesises bugs into repos (LM-modify, LM-rewrite, procedural, PR-mirror) and keeps only bugs that break at least one test. Result: 52k tasks, 250+ environments [README].
- Training: **5,016 Claude 3.7 Sonnet trajectories**; Qwen2.5-Coder-32B full FT with torchtune (LR 1e-4, ≤5 epochs, global batch 8, 32k context, 2–8 H100) reached **40.2%** Verified pass@1 (+33 points) [snippet].
- Scaling: 100 trajectories → 14.3%, 5,016 → 40.2%, rising monotonically [snippet]. PR-mirror and LM-rewrite bugs worked best per 1k samples (~9%) [snippet]. "Easy" trajectories degrade performance [snippet].
- Transfer: use the procedural bug-synthesis pipeline on *new* repos to get private-repo-like tasks without a teacher, and apply the "drop easy" filter. Our 32k context matches their training length.

**SWE-RL (Meta, 2025)**
- Method: RL on GitHub PR history with a rule-based reward (difflib similarity to the oracle patch). The pipeline is Agentless-style (localise, then rewrite whole files), not multi-turn [README].
- Results: Llama3-SWE-RL-70B reaches **41.0%** Verified. It also improved on out-of-domain tasks, where an SFT baseline degraded [snippet].
- Transfer: the similarity reward needs no Docker or test execution, which is cheap. It suits single-turn "write the patch" sub-agents, but full RL on a 31B model is still beyond our budget. No teacher needed.

**R2E-Gym / SWE-GEN (Jain et al., COLM 2025)**
- Data: 8.1k executable problems across 13 repos, built from commits with back-translated issues and generated tests [README].
- Training: SFT on **3,321 Claude 3.5 Sonnet trajectories** (from 2,048 environments), Qwen2.5-Coder-32B, LLaMA-Factory [snippet].
- Results: **34.4%** pass@1; **51%** with hybrid (execution + execution-free) verifiers [README].
- Transfer: environment source; verifier-adapter idea. Needs a teacher for the released trajectories.

**DeepSWE (Agentica + Together, 2025)**
- Base: Qwen3-32B, **RL only**, with rLLM. Data: 4.5k R2E-Gym problems. Compute: 64 H100 × 6 days [snippet].
- Algorithm: GRPO++, which uses RLOO advantages, compact filtering (mask trajectories that hit max context/steps/timeout), no reward std normalisation and no entropy loss [snippet].
- Results: 23→42% in about 200 steps; **42.2%** pass@1, 71% pass@16, 59% with test-time scaling [snippet].
- Transfer: the *compact filtering* idea applies to our SFT data. Full RL is out of budget. No teacher needed.

**Skywork-SWE (2025)**
- Data: 10,169 validated tasks from 2,531 repos; 8,209 trajectories [snippet].
- Results: Qwen2.5-Coder-32B reaches **38.0%** pass@1 and 47.0% with TTS. There is a clear log-linear data-scaling law with no saturation at 8k [snippet].
- Transfer: more trajectories keep helping, and repo diversity is emphasised.

**SWE-Dev (THUDM, ACL Findings 2025)**
- Data: test-case construction pipeline; trajectories from DeepSeek-V3 with OpenHands. 17k unevaluated and 2.3k correct trajectories [snippet].
- Results: 7B **23.4%**, 32B **36.6%** (about +30 points over base) [snippet].

**SWE-Lego (2026)**
- Data: 32k tasks and 18k validated trajectories (hybrid real + synthetic) [snippet].
- Results: Qwen3-32B **SFT-only** goes 23.2% → **52.6%**, and 58.8% with TTS@16 [snippet].
- Ablation: dataset +25.6 points, refined SFT (error masking + difficulty curriculum) +3.8, TTS +6.2 [snippet].
- Transfer: error masking and curriculum are cheap wins.

**SWE-Master (RUCAIBox, 2026)**
- Data: 12,567 SFT trajectories (SWE-Gym 2,948 / SWE-rebench 7,157 / R2E-Gym 2,462). Keeps tasks with mixed pass/fail rollouts [README].
- Training: SFT then GRPO; SFT 57.8% → RL **61.4%** pass@1, 70.8% TTS@8 [snippet/README]. The README says Qwen2.5-Coder-32B; verify this.
- Transfer: RL adds about 3–4 points over a strong SFT base, which is a small return per GPU-hour for us.

**Lingma SWE-GPT (Alibaba, 2024)**
- Method: process-centric SFT that simulates repository understanding → localisation → patch.
- Results: 72B **30.2%** Verified, 7B 18.2% [snippet].
- Transfer: supports a structured localise/edit sub-agent split.

**SWE-Fixer (InternLM, 2025)**
- Method: pipeline, not agent. BM25 plus a 7B retriever, and a 72B editor trained on 110k issue instances.
- Results: 23.3% Lite / **30.2%** Verified [snippet].
- Transfer: a cheap "edit given files" sub-agent adapter trained on PR data (issue + files → diff). This can use raw GitHub PRs with no teacher.

**Kimi-Dev (Moonshot, 2025)**
- Method: ~150B-token mid-training on issues/PRs, then Agentless RL with a full-test-suite reward.
- Results: **60.4%** Verified (workflow). With SFT on only **5k public trajectories** it runs as an SWE-agent at **48.6%** pass@1 [snippet].
- Transfer: skills learned in an Agentless setup act as a prior that makes a small agentic SFT set very effective. Our base already has that prior.

**Devstral (Mistral + All Hands)**
- Base: 24B, fine-tuned from Mistral Small 3.1 for the OpenHands scaffold.
- Results: Small 1.0 **46.8%**, Small 1.1 **53.6%** Verified [snippet]. Training data is not disclosed.
- Transfer: shows how much scaffold-specific tuning is worth.

**NVIDIA Nemotron**
- Data: Nemotron-SWE-v1 has 59k OpenHands trajectories from Qwen3-Coder-480B over SWE-Gym, R2E-Gym and SWE-rebench issues [snippet].
- RL: Nemotron 3 SWE-RL runs each rollout in an isolated container with binary test reward. There is a NeMo-RL two-stage SWE RL guide for Qwen3-30B-A3B [snippet].
- Transfer: large public SFT set, but it is distillation.

**Qwen3-Coder (Alibaba, 2025)**
- Method: long-horizon "Agent RL" run on **20,000 parallel environments** [snippet].
- Transfer: shows agentic RL at scale is an infrastructure game, and unreachable for us.

**Nebius SWE-rebench**
- Data: 21k+ tasks from 3.4k repos; 67,074 OpenHands trajectories (Qwen3-Coder-480B), 32,161 of them resolved [snippet].
- RFT checkpoints: Qwen3-30B-A3B **+24.6 pass@1**; Qwen3-235B-A22B at **61.7%** pass@1 [snippet].
- LoRA data curation: a 2026 study fine-tuned Qwen2.5-Coder-7B on this dataset with LoRA and scored trajectories on Efficiency and Style [snippet]. See arXiv 2607.17205.

**SkyRL-v0 (Berkeley Sky)**: multi-turn OpenHands RL on about 300 training samples; 7B went 11.0→14.6% [snippet]. This is small-scale RL with a small gain.

**Gemma-specific**
- vLLM serves Gemma 4 with `--tool-call-parser gemma4` [snippet].
- TRL added Gemma 4 multi-turn tool-format SFT support at launch [snippet].
- Unsloth supports Gemma 4 QLoRA. The 31B model is quoted at about 16 GB VRAM for QLoRA [snippet].
- For QAT checkpoints: train LoRA in bf16 on the *unquantized* QAT base, because Unsloth `load_in_4bit` re-quantises to NF4 and loses the QAT calibration [README, unsloth discussion #6389].
- We found **no published SWE-bench fine-tune of Gemma 3/4** and no report on LoRA served over a W4A16 compressed-tensors Gemma, so we are first here.

---

## 3. Method comparison

| Method | Data needed | Compute | Reported gain | Teacher? |
|---|---|---|---|---|
| SFT on ~500 teacher trajectories (SWE-Gym) | 2.4k envs, 491 traj | 1 H100, LoRA | +14 pts (→20.6%, weak base) | Yes |
| SFT on 5k teacher trajectories (SWE-smith) | 5k traj, 250 repos | 2–8 H100, full FT | +33 pts (→40.2%) | Yes |
| SFT at scale (Skywork, SWE-Lego, SWE-Master) | 8k–18k traj | multi-node | →38% / 52.6% / 57.8% | Yes (open or closed LLMs) |
| RFT / self-distillation (SWE-Gym Moatless, Nebius) | tasks + own rollouts | rollouts dominate; 1 GPU feasible | +3 pts (7B) … +0.7 (32B, weak scaffold); +24.6 (Nebius, stronger generator) | **No** if the generator is our own model |
| Filtering + error masking + curriculum (SWE-Lego, SWE-smith) | same data | ~0 extra | +3.8 pts; dropping easy traj helps | No |
| Agentless SFT from PRs (SWE-Fixer, Lingma) | 100k PRs | medium | 30.2% (72B) | No |
| Rule-reward RL on PRs (SWE-RL) | millions of PRs | large | →41.0% (70B) | No |
| Multi-turn RL with test reward (DeepSWE, SkyRL, Nemotron, Qwen3-Coder) | 0.3k–4.5k+ envs with tests | 64 H100 × 6 days (DeepSWE) | +19 pts from RL alone (DeepSWE); +3.6 over strong SFT (SWE-Master) | No |
| Verifier / reranker adapter (SWE-Gym, R2E-Gym) | success/fail rollouts | small SFT | +11 to +17 pts at best-of-n | No if labels come from our rollouts |

---

## 4. Sources

- SWE-Gym: https://github.com/SWE-Gym/SWE-Gym ; paper https://nlp.cs.berkeley.edu/pubs/Pan-Wang-Neubig-Jaitly-Ji-Suhr-Zhang_2025_SWEGym_paper.pdf (arXiv 2412.21139)
- SWE-smith: https://github.com/SWE-bench/SWE-smith ; arXiv 2504.21798 ; https://swesmith.com/blog.html (blocked)
- SWE-RL: https://github.com/facebookresearch/swe-rl ; arXiv 2502.18449
- R2E-Gym: https://github.com/R2E-Gym/R2E-Gym ; https://r2e-gym.github.io/assets/paper.pdf
- DeepSWE / rLLM: https://github.com/agentica-project/rllm ; https://www.together.ai/blog/deepswe (blocked; snippets) ; https://huggingface.co/agentica-org/DeepSWE-Preview
- Skywork-SWE: arXiv 2506.19290 ; https://huggingface.co/Skywork/Skywork-SWE-32B
- SWE-Dev: https://github.com/THUDM/SWE-Dev ; arXiv 2506.07636
- SWE-Lego: arXiv 2601.01426 ; https://huggingface.co/SWE-Lego/SWE-Lego-Qwen3-32B
- SWE-Master: https://github.com/RUCAIBox/SWE-Master ; arXiv 2602.03411
- Lingma SWE-GPT: https://github.com/LingmaTongyi/Lingma-SWE-GPT ; arXiv 2411.00622
- SWE-Fixer: https://github.com/InternLM/SWE-Fixer ; arXiv 2501.05040
- Kimi-Dev: https://moonshotai.github.io/Kimi-Dev/ ; arXiv 2509.23045
- Devstral: https://mistral.ai/news/devstral-2507/
- Nemotron SWE: https://huggingface.co/datasets/nvidia/Nemotron-SWE-v1 ; https://docs.nvidia.com/nemo/rl/latest/guides/swe-rl-qwen3.html (blocked)
- Qwen3-Coder: https://qwenlm.github.io/blog/qwen3-coder/
- Nebius SWE-rebench: https://nebius.com/blog/posts/swe-rebench-dataset ; https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories ; https://huggingface.co/nebius/SWE-rebench-openhands-Qwen3-30B-A3B
- LoRA data curation for code agents: arXiv 2607.17205
- SkyRL: https://github.com/NovaSky-AI/SkyRL ; https://sky.cs.berkeley.edu/project/skyrl/
- LoRA Without Regret: https://thinkingmachines.ai/blog/lora/
- vLLM LoRA over compressed-tensors W4A16: https://github.com/vllm-project/vllm/issues/50059 ; fix PR https://github.com/vllm-project/vllm/pull/50278
- vLLM Gemma 4 LoRA: https://github.com/vllm-project/vllm/issues/39246 (PR #39291)
- Gemma 4 QAT + LoRA: https://github.com/unslothai/unsloth/discussions/6389 ; https://github.com/ghchinoy/gemma4-tuning/blob/main/skills/gemma-qat-tuning/SKILL.md
- Gemma 4 function calling: https://ai.google.dev/gemma/docs/capabilities/text/function-calling-gemma4 ; https://docs.vllm.ai/projects/recipes/en/stable/Google/Gemma4.html ; https://github.com/huggingface/transformers/pull/45257
- Gemma 4 31B SWE-bench Verified 53.9%: https://www.vals.ai/models/google_gemma-4-31b-it
