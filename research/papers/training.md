# Training papers: SWE-Gym, SWE-smith, R2E-Gym, SWE-RL (full-text read)

Read on 2026-09-24 from plain-text extractions of the four PDFs, including all appendices. The NeurIPS checklist in SWE-RL is boilerplate and was only skimmed.

**Page convention.** "p. N" counts pages starting at 1. The text before the first `=== PAGE ===` separator is p. 1. In all four files this matches the page number printed on the PDF.

**Rule.** Every number below appears in the paper text or in a table. Numbers that exist only in figure images (for example, the curve values of R2E-Gym Fig. 2 or SWE-Gym Fig. 5) are marked *not in text*. Anything I infer rather than read is marked **[inference]**.

**Our setting, for reference.** Gemma 4 31B-it, served INT4 (W4A16) on vLLM 0.19.1 with a 32k context. Up to 8 LoRA adapters (r ≤ 128). ADK tool loop with an `edit_file` search/replace tool. About 120 hidden private-repo tasks with roughly 6 min per task. 129 dev tasks (fastapi 67, rich 48, requests 13, httpx 1). Compute is 1×A100/H100 80GB for a few days, with about 9 weeks left. Whether teacher distillation is allowed is still pending.

---

## 1. SWE-Gym: "Training Software Engineering Agents and Verifiers with SWE-Gym" (Pan, Wang et al., ICML 2025, arXiv 2412.21139v2)

### 1.1 Summary
1. This is the first executable training environment built from real GitHub issues: 2,438 Python tasks from 11 repos. Each task has a pre-installed Docker environment, unit tests and the real issue text. Environments were configured **by hand**.
2. They fine-tune Qwen2.5-Coder-Instruct 7B/14B/32B on **491 teacher trajectories** (GPT-4o and Claude 3.5 Sonnet) in OpenHands. The 32B model goes from 7.0% to 20.6% on SWE-bench Verified and from 3.0% to 15.3% on Lite.
3. Teacher-free self-improvement has mixed results. On-policy data *hurt* in OpenHands (15.3 → 8.7 on Lite). Iterative RFT in the shorter-horizon MoatlessTools scaffold helped 7B (7.0 → 10.0) and barely moved 32B (19.0 → 19.7).
4. A trajectory verifier (ORM, which predicts YES/NO from the trajectory) gives Best@16 = 32.0% on Verified from a Pass@1 of 20.6%. A **LoRA-trained verifier beat a full-FT one**.
5. Scaling curves are roughly log-linear in the number of trajectories (no saturation at 491) and in the number of rollouts. The authors conclude that the bottleneck is sampling compute, not task count or repo diversity.

### 1.2 Numbers
**Dataset and environment construction**
- Repo filter: created before 2022-07-01, more than 500 stars, at least 300 LoC, more than 500 PRs, more than 100 contributors. This gives 358 repos and **64,689 raw instances** (SWE-Gym Raw, no environments) (p. 3–4).
- 11 repos were set up semi-manually with version-by-version environments. The gold patch must pass more tests than the original code. This took about **200 human annotation hours and 10,000 CPU-core hours**. Result: **2,438 instances**, with **6 TB** of Docker images (p. 4). SWE-smith p. 34 gives an average of 2.6 GB per image.
- Repo distribution (Fig. 2, p. 4): pandas 737, MONAI 374, moto 343, mypy 257, dvc 225, dask 145, modin 107, pydantic 83, conan 75, hydra 66, bokeh 26.
- SWE-Gym Lite has 230 tasks: single-file, well described, simple gold patch, no error-message tests (p. 4).
- Table 2 (p. 4) compares SWE-Gym with the SWE-bench test set (in parentheses). The gold patch edits 69.8 (32.8) lines, 2.5 (1.7) files and 4.1 (3.0) functions. There are 10.0 (9.0) F2P tests. Issues average 239.8 (195.1) words. SWE-Gym is *harder* than SWE-bench.

**Policy SFT with a teacher (OpenHands CodeAct 2.1; bash plus file editor; browser off)**
- **491 successful trajectories** from gpt-4o-2024-08-06 and claude-3-5-sonnet-20241022. They average about 19 turns and about 19k tokens (p. 5). Table 10 (p. 16) gives the provenance:
  - GPT-4o on Lite with T = 0, max 30 turns: 19 successes (8.26%).
  - T ∈ {0.2, 0.3, 0.4, 0.5, 0.8}: 11–21 successes each, for a cumulative 106.
  - With max 50 turns: GPT-4o Lite 19, Claude Lite 67 (29.1%), GPT-4o full set 111 at T = 0 and 188 at T = 1. That is 299 of 4,876 attempts, and the paper says it is an underestimate because of infrastructure errors.
- Table 8 (p. 14) gives trajectory statistics.
  - **Successful runs (491):** 39.9 messages on average; tokens mean 18,578, median 15,999, p90 31,632, p95 39,512, max 81,245.
  - **Failed runs (5,557):** mean 17,218 tokens, max 167,834.
  - About 10% of successful teacher runs exceed 31.6k tokens **[inference from p90]**.
- Table 3 (p. 5) gives zero-shot vs fine-tuned resolve rates. The standard error bars shown with each figure are omitted here.

  | Size | Lite | Verified |
  |---|---|---|
  | 7B | 1.0 → 10.0 | 1.8 → 10.6 |
  | 14B | 2.7 → 12.7 | 4.0 → 16.4 |
  | 32B | 3.0 → 15.3 | 7.0 → 20.6 |

- **Stuck in loop** means the same action three times in a row. On Verified, 32B zero-shot is stuck in 29.4% of runs and fine-tuned in 23.8%. Across settings, fine-tuning cuts it by 4.6–18.6 points, except 32B Lite, where it rose 1.5. Empty-patch rate: 7B Verified 45.8 → 33.8; 14B 44.9 → 14.5; 32B Verified 9.5 → 13.8, which went up (p. 5).
- Hyperparameters (p. 13, B.2): torchtune **full FT, lr 1e-4, up to 5 epochs, global batch 8, max context 32,768**, on 2–8×H100. Evaluation is bounded by 100 turns or the 32k context (p. 15).

**Self-improvement (teacher-free)**
- OpenHands: the fine-tuned 32B samples 6 rollouts per task at T = 0.5, giving **868 on-policy successes**. Retraining the base 32B on 868 on-policy plus 491 off-policy trajectories **drops Lite from 15.3 to 8.7** (p. 5–6). The authors blame the simple policy-improvement method or the base strength. This is a warning for pure self-RFT on long-horizon agents.
- MoatlessTools (specialized workflow, shorter horizon). Zero-shot Lite is already 7B 7% and 32B 19%, versus 1% and 3% in OpenHands (p. 6). Iterative RFT does 30 rollouts per task at **T = 1.0** on SWE-Gym Lite, keeps the successes and fine-tunes. Table 4 (p. 6), RR / EP (resolve rate / empty-patch rate):
  - 7B: zero-shot 7.0 / 56.3 → iteration 1 9.0 / 29.0 → iteration 2 10.0 / 23.3.
  - 32B: 19.0 / 24.3 → 19.7 / 18.3 → 19.7 / 9.7.
  - "After two iterations, further improvements are negligible."
- **Per-instance cap** (Table 6, p. 13), 7B, Lite RR / EP:

  | Cap | Trajectories | RR | EP |
  |---|---|---|---|
  | 0 (zero-shot) | – | 7.0 | 56.3 |
  | 1 | 36 | 9.0 | 37.3 |
  | 2 | 62 | 9.7 | 29.0 |
  | 3 | 82 | 7.7 | 43.7 |
  | no cap | 172 | 9.3 | 30.7 |

  They chose cap 2 and rank trajectories by **fewer model response rounds** (p. 6). Fig. 6 (p. 15): success over 30 rounds at T = 1 is long-tailed toward easy tasks.
- Moatless hyperparameters (p. 15, B.3):
  - Context 10,240.
  - 7B: full FT with torchtune on 4×H100, bs 8, lr 2e-5, 5 epochs.
  - **32B: Unsloth LoRA on a single H100, rank 64, lr 5e-4, bs 8, 5 epochs.** The verifier uses the same configuration.
  - The agent was served in **FP8 with "minimal effects on model performance"** (p. 15).

**Verifiers and inference-time scaling**
- OpenHands ORM (p. 7). Qwen2.5-Coder-32B learns to output `<YES>` / `<NO>`. The data has 443 off-policy and 875 on-policy successes, trajectories are limited to 32k tokens, and the same number of failures is sampled, for **2,636 trajectories** in total. Score r = exp(l_y) / (exp(l_y) + exp(l_n)).
- Fig. 3 (p. 7), fine-tuned 32B agent on Verified. Pass@k: 20.6 at k = 1, 24.8 at k = 2, 28.8 at k = 3, 31.6 at k = 4, 37.8 at k = 8, **42.8 at k = 16**. Best@k: 20.6, 22.2, 24.4, 25.9, …, **32.0 at k = 16**. The text says Best@8 = 29.8. The figure's 8th label reads 29.3 and its 9th reads 29.8, so the text and the figure disagree by one position. The first rollout is at T = 0 and the rest at T = 0.5.
- **The LoRA verifier (Unsloth, at most 2 epochs) scored 29.8 Best@8, versus 27.2 for the full-FT verifier** (p. 7, p. 15).
- Verifier data ablation (Fig. 8, p. 20; text on p. 7). An on-policy plus off-policy mix is best at about 27 Best@8. Off-policy-only plateaus at about 22%.
- Moatless verifiers, trained with LoRA, cap 2 successes per instance and balanced failures (p. 8). The 7B verifier with the 7B policy goes from 10 to 13.3. **The 32B verifier with the 32B policy goes from 19.7 to 26.3** (Best@8 = 26.0 in Fig. 4). The 7B verifier plateaus after k = 4. Fig. 4 (p. 8), 32B policy on Lite at T = 0.5:
  - Pass@k: 19.1 → 33.3 at k = 8.
  - Best@k with the 32B ORM: 19.1, 21.6, 22.6, 23.5, 24.3, 24.9, 25.4, 26.0.
  - Best@k with the 7B ORM: 19.3 → 21.2 at k = 6 → 21.0 at k = 8.

**Data scaling (§5.2, p. 8; Table 7, p. 14)**
- Random subsampling to 25/50/100% of 491 trajectories improves resolve rate steadily, especially for 32B. The exact values are in Fig. 5 and *not in text*.
- Deduplicating to one trajectory per instance leaves 294. Random-with-dedup and repo-ordered-with-dedup perform similarly. The authors conclude that more trajectories matter more than more repos or instances *at this scale*.
- Concurrent work (p. 13, Table 5): Nebius (Golubev et al.) used 80,036 trajectories and a 72B model to reach 40.6 on Verified. Lingma 72B reached 30.2 Verified and 22.0 Lite.

### 1.3 Recipe details worth copying
- **Rejection sampling fine-tuning (RFT)**: keep only trajectories that pass the hidden tests.
- **Cap successes per task at 2–3.** Prefer the trajectory with the fewest turns.
- Sample at several temperatures (0 to 1) to get more distinct successes. Raising max turns from 30 to 50 found more successes.
- For the verifier, use a balanced YES/NO dataset that mixes on-policy and off-policy trajectories, and read the probability from YES/NO token log-probs. LoRA is fine and possibly better. The prompt template is in App. B.6 (p. 17–18). It is a judge system prompt with the trajectory string, and the assistant target is `<judgement>YES</judgement>`.
- Loss masking is **not stated** in the paper. The implication is standard chat SFT on assistant turns, but I could not verify it **[uncertain]**.
- Environment construction is manual and expensive (200 hours, 6 TB). **Do not copy this process. Reuse the public images if storage allows.**

### 1.4 Transfer to us
- The base-strength gap matters. Their base scores 7% on Verified; Gemma 4 31B is reported at about 54% on Verified (see `02_training_open_models.md`, [snippet]). Their +13.6 comes from teaching a weak model the scaffold. For us the analogous gain is *fitting our ADK tool schema and the 6-minute / 32k budget*, not raw skill **[inference]**.
- Their metrics that transfer to us are **empty patch**, **stuck-in-loop** and average turns. We should log these on the dev set before and after each adapter.
- **Teacher-free warning.** The only on-policy RFT for a long-horizon agent in this paper *hurt*: 15.3 → 8.7, after mixing 868 on-policy with 491 teacher trajectories and retraining from base. The positive teacher-free result (Moatless) came from a *short-horizon* scaffold with a base that was already competent, and it saturated after 2 iterations. Gemma 4 is much stronger than their 32B base, which makes self-RFT more plausible for us, but this paper gives **no direct evidence** that it works for a strong base in an agentic loop.
- LoRA evidence: 32B LoRA at r = 64 on 1 H100 was their policy recipe in Moatless, and LoRA beat full FT for the verifier. Both support LoRA at our scale.
- FP8 serving caused "minimal effects". This is weak, indirect support that a LoRA trained in bf16 can survive low-precision serving. INT4 is harsher, so we still have to validate on the real stack **[inference]**.
- **What does not fit.** Using the SWE-Gym images wholesale (6 TB) and repeating manual environment construction. Best@16 at test time will not fit 6 minutes unless rollouts run in parallel.

---

## 2. SWE-smith: "Scaling Data for Software Engineering Agents" (Yang, Lieret, Jimenez et al., arXiv 2504.21798v2)

### 2.1 Summary
1. The approach inverts SWE-bench. First build **one environment per repo, at the latest commit**. Then *synthesize bugs* that break existing passing tests. The broken tests become the Fail-to-Pass (F2P) tests.
2. There are four bug generators: LM Modify/Rewrite, procedural AST mutation, PR Mirror (an LM reverts a real PR onto the current code), and Combine (merging several validated bugs). Issue text is generated by an LM.
3. The result is **50,137 instances from 128 repos**. It cost $1,360 and about 20 human hours, and needs 295 GB of images (125 images). SWE-Gym by comparison has 2.4k instances in 6 TB.
4. Qwen2.5-Coder-32B trained on **5,016 Claude-3.7 trajectories** reaches **40.2% Pass@1** on SWE-bench Verified (SWE-agent-LM-32B). At a matched 500 trajectories it scores 28.2%.
5. Ablations:
   - PR Mirror ≈ LM Rewrite ≈ Procedural > LM Modify as training data.
   - LM-generated issues ≈ real issues. Issues that leak the F2P test hurt.
   - More repos helps, roughly logarithmically.
   - Task difficulty does not predict training value.
   - Easy, repeatedly solved tasks hurt, so cap at 3 per task.
   - The main failure modes of the student are repetitive actions and hitting step or cost limits.

### 2.2 Numbers
**Collection (p. 3–4, App. A–C)**
- Candidate repos come from the top 5,000 PyPI packages, sorted by stars. Repos with fewer than 1,000 stars and the 12 SWE-bench test repos are removed (p. 3).
- An environment is accepted if more than 80% of existing tests pass (p. 3).
- Automated install: SWE-agent with Claude 3.5 Sonnet, at most $2 and 150 calls. The average cost was **$0.72 and 17 steps**, and most runs finish in about 2 minutes (p. 19). Manual review took 3–20 minutes per repo, about 18 hours for 128 repos, and 17 repos were abandoned (p. 19). The main text gives about 7 minutes per repo for the install spec plus about 1 minute for the test-log parser (p. 3–4).
- Validation: apply the bug and run the test suite. Keep the bug only if at least one previously passing test fails. **Test-run cap: 2 minutes** (p. 3).
- Table 1 (p. 4):

  | Strategy | Yield | Instances | Cost per candidate | Median F2P | Median lines |
  |---|---|---|---|---|---|
  | Combine | 96.9% | 10,092 | 0¢ | 15 | 11 |
  | LM Modify | 56.0% | 17,887 | 0.38¢ | 4 | 3 |
  | LM Rewrite | 35.0% | 4,173 | 3.93¢ | 4 | 24 |
  | PR Mirror | 33.8% | 2,344 | 5.53¢ | 3 | 14 |
  | Procedural | 40.2% | 15,641 | 0¢ | 7 | 5 |
  | **Total** | 50.1% | **50,137** | 2.32¢ | 6 | 5 |

- Costs (p. 4): $1,000 for bugs, $160 for installs, $200 for issues on 10k bugs. **Issue text costs 2.54¢ each.** Average is 381 instances per repo, with a maximum of 2,277 (pandas).
- Table 10 (p. 32): 100,074 candidates → 50,137 instances. Selected procedural yields:
  - Invert If 49.44%, Remove Assign 48.65%, Class Rm Funcs 47.09%, Ctrl Shuffle 44.34%, Remove Cond 43.7%.
  - Op Swap 22.56%.
  - Class Shuffle Funcs **1.88%**, which is useless.
  - Lower test coverage means lower yield (p. 33).
- Table 12 (p. 33), median (IQR) F2P / lines / functions / files:

  | Strategy | F2P | Lines | Functions | Files |
  |---|---|---|---|---|
  | Combine | 15 (5–48) | 19 | 2 | 1 (1–2) |
  | LM | 4 | 6 | 1 | 1 |
  | PR Mirror | 3 | 20 (8–55) | 2 | 1 (1–2) |
  | Procedural | 7 | 7 | 1 | 1 |

- Storage (p. 34): **125 images, 290.54 GB**. SWE-bench needs 1.2 TB for 2,294 instances.
- Flask case study (p. 34–35):
  - SWE-bench approach: 11 instances from 2,434 PRs, about 38 human hours in total, **207 minutes per instance**.
  - SWE-smith approach: 267 valid bugs from 402 candidates, 10 minutes of setup plus 23 minutes of generation ($2.47) plus 14 minutes of validation. That is **10.6 seconds and $0.00613 per instance**.
  - Bug coverage of the test suite: 89% for SWE-smith vs 7.25% for SWE-bench.
- PR Mirror:
  - Skips PRs that change more than 8 files. Crawls PRs from 2023-01-01 onwards, with a few exceptions (p. 26–27).
  - Sanity check on 100 Django SWE-bench PRs: **92 recovered**, of which 84 break identical F2P tests (p. 27).
  - Only 708 of the 2,345 mirrored PRs (30.19%) had a real linked issue (p. 36).
- Bug-generation LM is **o3-mini-2025-01-31** (p. 22). The issue-generation LM is **not named** in the text **[uncertain]**.
- Difficulty model (p. 4–5, App. E): Qwen2.5-32B with LoRA, trained on 1,699 SWE-bench Verified human difficulty labels, 75.3% accuracy. Mean scores on the 1/5/9 scale (Table 14, p. 38):

  | Dataset | Score |
  |---|---|
  | SWE-bench | 5.01 |
  | SWE-bench Verified | 3.96 |
  | SWE-Gym | 5.62 |
  | LM Modify | 3.30 |
  | Procedural | 3.60 |
  | PR Mirror | 4.88 |
  | LM Rewrite | 5.27 |
  | Combine | 5.72 |

**Training and results**
- Expert: Claude 3.7 Sonnet in SWE-agent, **75 steps max, $2 cap** (p. 5, 39). Student inference: 75 steps, **T = 0**, **only the 5 most recent tool outputs kept in history** (p. 40).
- Curation of the final set (p. 5–6):
  - Initial ablations gave 5,105 trajectories.
  - Adding all PR Mirror and LM Rewrite instances raised this to 6,457 successes.
  - They attempted 8,686 unique instances (17.3% of the dataset), 17,906 attempts in total, **36% resolve rate**.
  - Capping at **3 trajectories per instance** gives the **final 5,016**.
- Table 16 (p. 41) provenance of the final curation: LM Rewrite 3,574 instances → 1,003 trajectories; PR Mirror 1,049 → 349.
- Composition (Tables 17–18, p. 42):
  - By bug type: PR Mirror 1,848, LM Rewrite 1,532, Procedural 1,495, Combine-file 123, Combine-module 7, LM Modify 11.
  - 123 repos, 91 of them with at least 10 trajectories. Top repos: moto 378, pandas 320, conan 243, pydantic 209.
  - **Average of 58 turns (29 actions)** per trajectory (p. 42).
- Hyperparameters (p. 38, F.1): torchtune **full FT, lr 5e-5, up to 3 epochs, max context 32,768**, on 2–8×H100 on Modal.
- **Format conversion.** The expert used function calling, while the student emits XML-tagged thought and action. "Fine-tuning directly on the expert trajectories does not work" without converting the format (p. 39).
- Table 3 (p. 6), Lite / Verified:
  - SWE-agent-LM-7B (2k trajectories): 11.7 / 15.2.
  - SWE-agent-LM-32B (5k trajectories): 30.7 / **40.2**. The +33.4 gain implies a base of about 6.8 on Verified **[inference]**.
  - SWE-Gym-32B: 20.6 on Verified. R2E-Gym-32B: 34.4 on Verified.
- Matched size (p. 6): 1,000 instances run by Claude 3.5 (800) and GPT-4o (200), then 500 successful trajectories, gives **28.2% on Verified**. The paper calls this "a relative difference of +8.2%" over SWE-Gym and "+0.7%" over R2E-Gym. The absolute gap to SWE-Gym's 20.6 is 7.6, so the paper's baseline numbers here are **[unclear]**.
- Scaling (Fig. 1 and Fig. 23, p. 1 and 43):

  | Trajectories | RFT | No filter |
  |---|---|---|
  | 100 | 14.3 | 10.2 |
  | 200 | 22.4 | 19.7 |
  | 400 | 27.8 | 18.3 |
  | 800 | 30.1 | 23.4 |
  | 1.6k | 33.4 | 27.8 |
  | 5k | 40.2 | – |

  The "No filter" column samples trajectories at random, including failures. **Filtering to successes wins by roughly 4–10 points at every size.**
- Pass@k (Fig. 22, p. 43): 40.2 at k = 1, 44.5, 49.0, 51.5, 53.4, 54.8 at k = 6.
- Ablations (7B student, Claude 3.7 expert, Verified):
  - Bug type (Table 4, p. 7), with each strategy capped at 507 trajectories for training: LM Modify 5.7, LM Rewrite 8.8, Procedural 8.6, **PR Mirror 9.2**.
  - Issue type (Table 5, p. 7), 600 PR Mirror instances capped at 259 trajectories: Fixed template 6.4, F2P test 7.3, LM 7.7, Original 7.8.
    - Fixed templates gave 31% fewer unique actions (379 vs 550).
    - F2P-test issues made the student skip writing a reproduction script: 127 of 500 runs reproduced the bug vs 379 with LM issues (−66%) (p. 7).
  - Difficulty (p. 7): expert resolve rates on easy/medium/hard were 58.6 / 41.0 / 17.0%. Students trained on difficulty 2/4/6/8 mixes scored 12.4 / 10.8 / 13.6 / 12.2. **No correlation.**
  - Repositories (Fig. 5, p. 7–8), 700 trajectories from procedural tasks: 5 repos 10.3, 25 repos 11.5, 50 repos 12.9, 100 repos 15.1. Roughly log-linear.
  - Specialization on SymPy (p. 8, Fig. 4), using 700 trajectories from 1,276 procedural SymPy tasks:
    - 7B, 100 repos → SymPy only: SymPy subset **13.6 → 21.2**, general 15.3 → 14.0.
    - Continued training of the 32B: SymPy subset **33.3 → 42.4**, general 40.2 → 38.3.
- Behaviour (p. 8–9, 45):
  - Steps: 24.9 for the student vs 29.1 for Claude. On tasks both solved: 24.8 vs 25.6.
  - Accuracy of naturally terminated submissions: 60% vs 63%.
  - **More than 25% of student trajectories have a repeated base command at least 10 times in a row, vs under 4% for Claude.** A repeat of length 10 corresponds to an 89% failure probability. 73% of the longest repeats are `str_replace_editor view`.
  - **53% of student failures hit runtime limits**, often before any source edit.
  - Scaffold anti-repetition hacks (warnings, resampling) cut repetition but *lowered* the resolve rate to 38.4%.
- SWE-bench Multilingual (p. 42–43): Claude 3.7 43%, SWE-agent-LM-32B 8.4%, base Qwen 6.5%. **The gains did not transfer to other languages**, and the student wrote Python-like syntax in non-Python repos.

### 2.3 Recipe details worth copying
- **Environment per repo, not per task.** Install once at HEAD, check that more than 80% of tests pass and save one image. Every bug from that repo reuses the image. This is the single biggest cost saver.
- **Bug generators, cheapest first:**
  1. **Procedural AST mutations** (Table 8, p. 23), 13 operators, $0: invert if/else, shuffle lines, change constants ±1, break operator chains, swap operands, change operator, remove loop/conditional/assignment/try-with wrapper, remove class methods, remove base class, shuffle methods (skip the last one: 1.88% yield).
     - Candidates are filtered by criteria (Table 7), including min/max "complexity" (conditionals + loops + boolean ops + try blocks + comparisons), to avoid getters and setters and giant functions.
     - Each change is applied with a probability ("likelihood") so bugs do not become too hard (p. 23).
  2. **LM Rewrite**: blank out a function body, give the LM the whole file with the signature and docstring, and ask it to reimplement (Fig. 13, p. 21). It yields harder tasks and is as good as PR Mirror for training (8.8 vs 9.2).
  3. **PR Mirror**: for each merged PR touching `.py` files (≤ 8 files), give the LM the PR diff plus the *current* file and ask for the full file with the PR reverted. Plain `git apply --reverse` fails for most PRs because the code has drifted (p. 26). A reasoning model worked best (o3-mini).
  4. **Combine**: 2–4 validated bugs in the same file (limit 3 per file, 40 combos), or 2–5 bugs across files in the same module (depth 2, limit 10, 100 combos). This yields multi-file and multi-function tasks (p. 24–26).
  - LM Modify, "introduce a bug", is **the worst training data** (5.7). It mostly swaps variables. Skip it.
  - Prompt must-haves for any LM bug generator: no comments marking the bug, no syntax errors, do not change the signature (p. 20, 22).
- **Issue generation** (Fig. 18, p. 36). The inputs are one random SWE-bench Verified issue as a *style demonstration*, the bug diff, the test output and the source of one F2P test. Instructions:
  - Mimic the demonstration's style, including sloppiness.
  - Do not explain the fix.
  - **Do not mention pytest or the failing test names.**
  - Include a reproduction snippet with the expected vs actual output.
- **Agent prompt (Fig. 20, p. 39)**: explore → write a reproduction script → edit → rerun the reproduction → think about edge cases. Framed as a "PR description", which matches our task framing.
- **Data rules:**
  - Keep only successful trajectories.
  - Cap at 3 per task.
  - Prefer PR Mirror and LM Rewrite.
  - Maximise the number of repos.
  - Convert every trajectory into the *exact* tool-call format the student will emit at inference.
- **Context management at inference**: keep only the last 5 tool outputs (p. 40). This is directly relevant to fitting in 32k.
- **Fixing repetition.** Do not rely on scaffold anti-loop hacks. Repetition is a symptom of the task being out of reach, not a cause (p. 45).

### 2.4 Transfer to us
- **This is the best template for building our environments**, and it works without a teacher. Procedural bugs need no LLM at all. LM Rewrite, PR Mirror and issue text can be generated by Gemma 4 itself instead of o3-mini or Claude **[inference: quality unverified with Gemma; see risks]**.
- The public SWE-smith dataset (50k tasks, 125 images) is usable, but its bug text and issue text were produced by a proprietary LLM (o3-mini for bugs; the issue LM is unnamed). Using the *tasks* is not trajectory distillation. Still, if the organizer's ruling is strict, **regenerate the issue text with Gemma 4** (2.54¢ per issue with an API LLM; free locally), or use only procedural bugs plus our own issues **[judgement call; flag to the team]**.
- The repo list (Table 6, p. 18) contains several repos adjacent to our dev repos: encode/starlette, python-hyper/h11, pallets/click, flask, jinja, marshmallow*, pydantic, tornado, bottle, graphene, gunicorn. It does **not** contain fastapi, rich, requests or httpx. That is good for keeping the 129-task dev set held out.
- Budget realism **[inference]**:
  - Their trajectories averaged 58 turns (29 actions) under a 75-step limit. Ours must finish in about 6 minutes and fit in 32k tokens. **We should generate with our own limits** (for example at most 30–40 actions, 32k tokens and 6 minutes of wall time) so the learned behaviour matches the test budget. SWE-Gym Table 8 shows that successful runs are shorter than failures on average.
  - With 1 GPU we cannot run 17,906 attempts with a 31B model in 3 days. Target 3–6k attempts and 1–2k successes (see §5).
- How many trajectories we need:
  - For a weak base: 100 gives about +7, 500 gives +21, 1.6k gives +27, 5k gives +33.
  - For Gemma 4, the ceiling on gains is lower. 500–1,500 successful, capped, diverse trajectories should capture most of the scaffold-fit gain **[inference]**.
- The repo-count result (log-linear, 5 → 100 repos gave 10.3 → 15.1) matters most for us because the hidden repos are private. **Aim for at least 50 repos, not 5 repos with many tasks each.**
- Specialization boosts the target repo by 7–9 points. We cannot specialize to hidden repos. Training on fastapi/rich would inflate the *dev* score without helping on the hidden test, so **exclude the 4 dev repos from training** if the dev set is to stay an honest held-out.
- **What does not fit.** 32k context, 3 epochs and full FT on 2–8×H100 means LoRA on 1 GPU instead. 17.9k expert attempts at $2 each is a teacher-dependent path anyway.

---

## 3. R2E-Gym: "Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents" (Jain, Singh et al., arXiv 2504.07164v1)

### 3.1 Summary
1. SWEGEN builds tasks from **commits** rather than issue-linked PRs:
   - Filter commits with heuristics plus an LLM judge.
   - Build environments by searching over dependency pins.
   - Use existing F2P tests, or **generate F2P tests** when the commit has none.
   - **Backtranslate** the issue text from the diff *plus the failing-test execution output*.
2. The result is 8,135 tasks, or 4,578 in R2E-Gym-Subset after removing SWE-bench repos (10 repos). That is about 2.5× more than PR/issue-based collection.
3. SFT of Qwen2.5-Coder-32B on **3,321 Claude-3.5-v2 trajectories** from 2,048 tasks gives **34.4% Pass@1** on Verified (SWE-Gym at the same size: 20.6).
   - Synthetic issues were as good as real ones (27.8 vs 28.0 at 400 trajectories).
   - **Training on thoughts matters** (34.4 vs 30.4).
4. Verifier analysis:
   - Execution-based (EB): a trained testing agent plus regression tests. Its weakness is low distinguishing power.
   - Execution-free (EF): a YES/NO trajectory ORM. It is biased by the agent's own "I fixed it" thoughts.
   - Each saturates at about 43% Best@26.
5. **Hybrid**: EF top-n filter plus EB test score gives **51.0% Best@26** (49.4 at Best@16).

### 3.2 Numbers
- Dataset: R2E-Gym 8,135 tasks; Subset 4,578 (Table 1, p. 3). App. B calls it "R2E-Gym-lite" with 4,538 environments. **The two counts are inconsistent in the paper** (p. 19).
- Commit filters (App. A, p. 15):
  - At most 5 non-test files and at most 100 edited lines (non-test).
  - Patch at most 2,000 characters.
  - At most 1 deleted entity, at most 3 added entities, at most 3 edited entities.
  - At most 10 statement-level changes.
  - Plus an LLM-as-judge filter.
- Installation (p. 15–16): parse requirements and setup.py, then try candidate dependency configurations (Python/numpy/setuptools versions) until one builds. "Semi-manual and challenging to scale."
- Test generation (p. 16): Agentless-style reproduction tests, **with the ground-truth patch given as context**.
- Issue backtranslation (p. 16–17):
  - Inputs: commit message, non-test patch, test-file changes, old (failing) and new (passing) execution output, test function code and extracted assertion failures.
  - Rules: do not mention test names or files, do not reveal the solution, include short example code, state expected and actual behaviour.
  - The LLM used is **not named** **[uncertain]**.
- Patch minimization (p. 18): iteratively drop hunks while the tests still pass, to find the minimal gold patch.
- SFT (p. 4, 19):
  - Minimal OpenHands-based ReAct scaffold with 4 tools: file_editor, search, execute_bash, submit. No internet.
  - Trajectories from **sonnet-3.5-v2 at T = 0.2**, at most **40 steps, 32K tokens, 10-minute total timeout, 90 s per action**.
  - **3,321 successes from 2,048 tasks.**
  - LLaMA-Factory **full SFT, 2 epochs, batch 8, lr 1e-5, warmup 0.1, max context 20K** ("due to computational constraints").
- Table 3 (p. 4), Base / SWE-Gym / R2E-Gym:

  | Size | Lite | Verified |
  |---|---|---|
  | 7B | 1.0 / 10.0 / 11.0 | 1.8 / 10.6 / 19.0 |
  | 14B | 2.7 / 12.7 / 20.67 | 4.0 / 16.4 / 26.8 |
  | 32B | 3.0 / 15.3 / 23.77 | 7.0 / 20.6 / **34.4** |

- Trajectory scaling (p. 4; Fig. 2 values *not in text*): trained on 100 to 3,200 trajectories. **The 14B model saturates at about 800 samples. The 32B model keeps improving, with diminishing returns.**
- Real vs synthetic issues (p. 4–5, Fig. 3): 400 trajectories each, **28.0 vs 27.8**.
- With vs without thoughts in the SFT target: **34.4 vs 30.4** (Fig. 3; the text on p. 5 says 34.2 vs 30.4).
- Inference scaling (p. 6–10):
  - 1 rollout at T = 0 plus 25 at T = 0.8/0.9 gives **Pass@26 = 64.4%**.
  - Testing agent: 7 tests at T = 0.8, with a Django in-context starter example that helped about 2% of problems.
  - EB alone plateaus at **43.7**, EF alone at **42.8**.
  - For most problems, **fewer than 20% of generated tests distinguish** correct from incorrect patches. Toxic tests (pass wrong, fail right) reach up to 10% for some problems (p. 7).
  - EF input ablation (Fig. 7a, p. 8), accuracy / Best@26:

    | Verifier input | Accuracy | Best@26 |
    |---|---|---|
    | Patch + trajectory | 71.82 | 42.8 |
    | Patch only | 68.01 | 37.6 |
    | Trajectory without thoughts | 68.77 | 41.4 |

  - Hybrid: s_H = Top_n(s_EF) + s_EB. EB is the passing-test count, taken only among the patches with the maximum regression score (Eq. 1–2, p. 5, 8). The hybrid reaches **51.0 Best@26 and 49.4 Best@16** (Table 4, p. 6).
- Hybrid ablations (p. 9–10):
  - Regression tests only: 42.9 → 47.4. Adding generated tests: 51.0.
  - Agentless zero-shot tests instead of the trained test agent: 48.8.
  - Without Top-n: 49.8.
  - Going from 16 to 21 editing rollouts: 47.6 → 48.4. Adding 5 test rollouts instead: 49.3. Test rollouts are cheaper.
- Testing-agent SFT (p. 19–20): 2,203 sonnet trajectories, both positive and negative, "minimal rejection sampling". 40 steps, 20K tokens, 5-minute timeout, 60 s per action. Full FT of 32B, 2 epochs, bs 8, lr 1e-5, 20K context. It writes a script with M = 10 tests printing "Issue resolved/reproduced/Other issues".
- EF verifier (p. 21): **Qwen2.5-Coder-14B with LoRA rank 64, 2 epochs, bs 8, lr 1e-5, 32K context, warmup 0.1**. 5,700 balanced trajectories: SFT trajectories plus on-policy rollouts from the trained 32B. The lr of 1e-5 is unusually low for LoRA; it is copied from the paper as written.

### 3.3 Recipe details worth copying
- **Backtranslation with execution evidence.** Issue text generated from the diff alone is generic. Feeding the failing assertion and traceback produces specific, reproducible issues. Our problem statements are *PR titles and descriptions*, so the backtranslation prompt should target that register: title plus short description, including feature requests, not only bug reports **[inference]**.
- **Commits, not issues.** Any commit that passes the scope filters and has F2P tests (existing or generated) becomes a task. This covers *feature* commits too, which fits our PR-described tasks better than SWE-smith's break-then-restore bugs **[inference]**.
- **Keep thoughts in the SFT target.** Their +4 points came from the thoughts. For Gemma 4 this means keeping the thought channel content, if our scaffold/template carries it, in training targets rather than training on bare tool calls **[inference; depends on how our chat template renders thoughts]**.
- Trajectory limits (40 steps, 32K tokens, 10-minute total, 90 s per command) are close to our constraints. Copy them, scaled to 6 minutes.
- **Hybrid selection:**
  1. Filter candidates by regression tests (the minimum number of newly failing existing tests).
  2. Keep the EF top-n.
  3. Break ties with the count of passing generated reproduction tests.
- Regression-test filtering alone was worth +4.5 points. It needs **no model** and costs only test runtime.
- **An EF verifier must see the patch and should not trust the agent's thoughts.** Consider stripping the final self-congratulatory message from the verifier input **[inference from Fig. 7b / 13]**.

### 3.4 Transfer to us
- **SFT recipe:** 2 epochs, lr 1e-5 full FT, 20K context. For LoRA we should use a higher lr, around 1e-4 to 2e-4 (SWE-Gym's Moatless LoRA used 5e-4 at r = 64). The R2E LoRA verifier used 1e-5, so the right value is uncertain and we should sweep 5e-5, 1e-4 and 2e-4 on a small run **[inference]**.
- **How many trajectories we need.** 14B saturated at about 800. For a 31B strong base, **800–2,000** successful trajectories is the plausible regime **[inference]**.
- **Test-time selection needs k ≥ 8–16 rollouts.** At about 6 minutes per task this likely does not fit, unless the ADK tree runs rollouts in parallel and vLLM has spare throughput. What *does* fit:
  - One main run plus a cheap **regression-test check before `submit_patch`**. This is a scaffold feature, not training.
  - Possibly a best-of-2/3 with the regression filter plus a small EF-verifier adapter. SWE-Gym gains at k = 2–4 were +1.6 to +5.3 **[inference]**.
- A **testing-agent adapter** (reproduction-test writer) is a plausible second adapter. It can be trained teacher-free: generate tests with Gemma 4 and keep those that fail before and pass after the gold patch.
- **What does not fit.** 26 rollouts per task at test time. A 32B testing agent plus a 14B verifier as separate models (we get only LoRA slots on one base). Semi-manual per-commit dependency search at scale.

---

## 4. SWE-RL: "Advancing LLM Reasoning via Reinforcement Learning on Open Software Evolution" (Wei et al., Meta, NeurIPS 2025, arXiv 2502.18449v2)

### 4.1 Summary
1. RL on **real PR data without execution**. The policy sees the issue plus the *full contents* of the changed files and some relevant unchanged files. It writes `<think>` reasoning, then **search/replace edits**. The reward is `difflib.SequenceMatcher` similarity between the predicted and oracle patch, or −1 for bad format.
2. They train Llama-3.3-70B-Instruct with GRPO on 273k seed PRs: 1,600 steps, 512 H100s, about 32 hours.
3. **Llama3-SWE-RL-70B scores 41.0% on SWE-bench Verified** with the Agentless Mini pipeline, using 500 repair samples plus 30 reproduction tests for reranking. No proprietary teacher was used.
4. A **self-generated SFT baseline** scores 36.2 end to end. Its data came from Llama-3.3-70B itself, guided by the ground-truth patch and filtered. RL beats it on repair (34.8 vs 29.6 oracle-file repair) and on out-of-domain benchmarks, where SFT *regresses*.
5. A continuous similarity reward beats an exact-match reward (34.8 vs 29.0). The exact-match reward stays near 0 during training.

### 4.2 Numbers
- Data (App. A, p. 23):
  - GHArchive events from 2015-01-01 to 2024-08-31. 4.6M repos cloned. 24M aggregated PRs, about 11M after filtering.
  - Filters: drop bot PRs (`[bot]`, dependabot, renovate, bump, automerge), empty or huge changes, and PRs where every hunk is flagged by the CodeLlama filters (for example lock-file-only or version bumps).
  - Seeds are high-quality PRs with at least one linked issue, where the issue describes a bug fix and the changes touch code files: **273k** (p. 3).
  - All SWE-bench repos are excluded.
  - **Relevant-but-unchanged files** are predicted by Llama-3.1-70B and added to the context. Without them the model learned to edit every file shown (p. 23).
- Reward (Eq. 1, p. 3): R = −1 for wrong format, otherwise compare(pred, gt) ∈ [0, 1].
- GRPO (Eq. 2, p. 4): group-normalized advantages with a KL penalty to the reference. **ε and β are not given in the text.**
- Training (p. 5):
  - **1,600 steps, 16k context, global batch 512 = 32 problems × 16 rollouts**, one Adam step per global step.
  - **512 H100s for about 32 wall-clock hours**, which is about 16k GPU-hours **[inference: 512 × 32]**.
- Evaluation (p. 5): 500 patches per issue at T = 1.0, top-30 reproduction tests, and the single highest-ranked patch is submitted.
- Table 1 (p. 6), Verified: **Llama3-SWE-SFT-70B 36.2; Llama3-SWE-RL-70B 41.0**. Also listed: SWE-Gym-32B 32.0, SWE-Fixer-72B 32.8, Lingma-72B 28.8.
- Table 2 (p. 6), repair only with oracle files and greedy decoding, format-correct % / resolved:

  | Model | Format correct | Resolved |
  |---|---|---|
  | Llama-3.3-70B (greedy) | 12.2% | 5.4 |
  | Llama-3.3-70B (20-sample majority vote, T = 0.6) | 44.6% | 16.6 |
  | SFT | 96.2% | 29.6 |
  | RL | 95.6% | **34.8** |

- Scaling (Fig. 4, p. 7):
  - Repair samples with 30 tests: 33.6 at 20, 35.6 at 40, 37.0 at 80, **40.0 at 160**, 40.6 at 320, 41.0 at 500. It plateaus after 160.
  - Test samples with 500 repairs: 38.8 at 1, 39.8 at 5, 40.6 at 10, 41.0 at 20, 41.0 at 30.
- Out-of-domain (Table 3, p. 7), base / SFT / RL:

  | Benchmark | Base | SFT | RL |
  |---|---|---|---|
  | HumanEval+ | 76.2 | 73.2 | 79.9 |
  | BCB-Hard (I) | 28.4 | 25.7 | 28.4 |
  | BCB-Hard (C) | 29.1 | 24.3 | 29.1 |
  | CRUXEval-I | 60.5 | 68.4 | 71.6 |
  | CRUXEval-O | 61.9 | 75.1 | 75.5 |
  | MATH strict | 63.2 | 54.0 | 73.7 |
  | MATH lenient | 70.9 | 71.7 | 73.7 |
  | MMLU | 86.49 | 85.26 | 86.82 |

  Significance claim: the improvements taken together are significant at 0.05 (p. 8).
- Reward ablation (Fig. 5, p. 8), format / repair: **discrete (exact match) 94.2% / 29.0 vs continuous 95.6% / 34.8**.
- SFT baseline (App. C, p. 25):
  - Llama-3.3-70B-Instruct synthesizes localization data (issue plus repo tree plus edited/relevant file paths as hints → reasoning plus a ranked file list). It is filtered so that all truly edited files are listed and ranked first.
  - It also synthesizes editing data: a search/replace edit generated *with the ground-truth PR and patch as guidance*, filtered so the format is valid and every SEARCH block matches the file.
  - The training mix also includes Llama 3 coding and general SFT data. **Trained on 2B tokens at 16k context.**
- Agentless Mini (App. B, p. 24–25):
  - File-level localization only; the repair step sees full files.
  - Reproduction tests print "Issue reproduced" or "Issue resolved" and must print "reproduced" on the original code.
  - Regression tests are the ones that pass before the change.
  - Reranking uses CodeT dual agreement: a consensus group (patches P passing the same test set T) is scored |P| × |T|², then majority vote within the group.

### 4.3 Recipe details worth copying
- **Our `edit_file` tool is search/replace, which is exactly SWE-RL's action format.** Their prompt (App. D, p. 25–26) and their filter ("every SEARCH block must match the file exactly") are directly reusable for data validation. A rejected SEARCH block is a common agent failure **[inference]**.
- **Teacher-free, ground-truth-guided self-synthesis (the SFT baseline).** Give the *same* base model the issue plus the gold patch as a hint. Ask it to produce reasoning plus edits that reach the gold patch. Filter mechanically, then train *without* the hint. With Llama-70B this took greedy format-correctness from 12.2% to 96.2% and repair from 5.4 to 29.6. This is the strongest *teacher-free SFT* number in the four papers. It is single-turn, not agentic.
- **Continuous similarity reward.** It needs no execution environment, so every PR in any repo becomes an RL task. It is cheap to compute and useful as a **partial-credit reward or a tie-breaker** alongside test pass/fail.
- **Put distractor files in the context** (relevant but unchanged) so the model does not learn "edit everything I'm shown".
- Scale up reproduction tests plus regression tests for reranking. Gains saturate at about 20 tests and about 160 samples.

### 4.4 Transfer to us
- Full SWE-RL (about 16k H100-hours, 70B, full-parameter RL) is **far out of budget**, by roughly 3 orders of magnitude **[inference]**.
- **What can fit as a small experiment [inference, untested]:**
  - Single-turn GRPO or rejection sampling on the *edit* subtask: issue plus the relevant files → search/replace, rewarded by patch similarity.
  - LoRA on 31B, with rollouts from vLLM with LoRA hot-swap.
  - Even 100 steps × 32 problems × 8 rollouts is about 25k generations of 1–4k tokens, several GPU-days on one H100.
  - Treat it as a phase-4 stretch goal. A cheaper variant with most of the effect is offline **RFT on the edit subtask**: sample 8 edits per task and keep those with high similarity or that pass the tests.
- **The ground-truth-guided self-synthesis is the best teacher-free idea for us.** It can be extended to agentic trajectories: run Gemma 4 in our scaffold with a *hidden hint* (for example the gold diff or the F2P test name in a system note), keep resolved runs, then **strip the hint and any hint-dependent text** before training.
  - The risk is that trajectories contain "impossible knowledge" (edits made without the exploration that would justify them). That teaches the model to guess.
  - Mitigations: prefer natural successes; use hints only on tasks with zero natural successes; drop trajectories where the edit precedes any read of the edited file **[inference, untested]**.
- **SFT regressed out-of-domain skills; RL did not.** For our single-purpose adapter this matters less, but it is another reason to use LoRA (weights stay close to the base) and to check for regressions on dev tasks from repos we did not train on.
- **Repair-rate evaluation with oracle files** (Table 2 style) is a cheap, fast proxy metric that avoids full agent runs. It could gate checkpoints on the edit-quality axis **[inference]**.

---

## 5. Cross-paper takeaways (what the evidence actually supports)

| Question | Evidence | Confidence for us |
|---|---|---|
| Is RFT (only successful trajectories) better than all trajectories? | SWE-smith Fig. 23: +4 to +10 at every size (p. 43) | High |
| Cap per task? | SWE-Gym cap 2 (Table 6, p. 13); SWE-smith cap 3 (p. 6, 41) | High (use 2–3) |
| Prefer shorter successes? | SWE-Gym ranks by fewer rounds (p. 6) | Medium |
| Difficulty-based selection? | No correlation (SWE-smith p. 7) | Medium (do not bother) |
| Repo diversity? | Log-linear, 10.3 → 15.1 for 5 → 100 repos (SWE-smith Fig. 5) | High, and essential for private hidden repos |
| Synthetic issues as good as real? | 27.8 vs 28.0 (R2E, p. 4–5); LM 7.7 vs original 7.8 (SWE-smith Table 5) | High |
| Leak test names in issue? | Hurts reproduction behaviour (SWE-smith p. 7) | High (do not) |
| Train on thoughts? | 34.4 vs 30.4 (R2E Fig. 3) | Medium-high |
| Exact tool format at train = inference? | "does not work" otherwise (SWE-smith p. 39) | High |
| LoRA OK? | Moatless 32B LoRA r64 lr 5e-4 (SWE-Gym p. 15); LoRA verifier > full (29.8 vs 27.2) | Medium (policy LoRA never compared head-to-head with full FT in these papers) |
| Teacher-free self-RFT, long horizon? | Hurt: 15.3 → 8.7 (SWE-Gym p. 5–6) | **Low**; the only direct evidence is negative, though with a much weaker base |
| Teacher-free self-RFT, short horizon? | +3.0 (7B), +0.7 (32B), saturated after 2 iterations (SWE-Gym Table 4) | Low-medium |
| Teacher-free GT-guided synthesis (single turn)? | 5.4 → 29.6 repair (SWE-RL Table 2) | Medium (single-turn only) |
| Verifier / best-of-n gains | +1.6 at k = 2, +5.3 at k = 4, +11.4 at k = 16 (SWE-Gym Fig. 3); hybrid +16.6 at k = 26 (R2E) | Real, but needs k ≥ 4 rollouts, which does not fit 6 minutes |
| Regression-test filter (no model)? | +4.5 inside hybrid (R2E p. 9) | Medium (needs multiple candidates) |
| Scaffold anti-loop hacks? | Reduced loops, lowered score to 38.4 (SWE-smith p. 45) | Medium (do not rely on them) |

The trajectories needed, in the papers' own regimes:
- SWE-smith: 100 → +7.5 and 500 → +21 over a base of about 6.8. **[inference: base from 40.2 − 33.4]**
- R2E: 14B saturates at about 800.
- SWE-Gym: 491 with no saturation.

For a strong base like Gemma 4, the recoverable gain is mostly behavioural (format, looping, empty patches, budget use). A few hundred to about 2k capped successes is the relevant range **[inference]**.

---

## 6. Recommended training plan (1 GPU, about 9 weeks, teacher-free by default)

**Premise and expectation.** Gemma 4 31B is a strong base. The published gains of +13 to +33 points are gains from ~7% bases, learned from teachers, so they **will not repeat for us**. The teacher-free evidence in these papers is thin: one negative agentic result and small positive short-horizon results. Expect **+0 to +5 points absolute on the dev set** from a self-RFT LoRA, most of it from fixing scaffold failures: invalid or rejected edits, loops, empty patches, running out of the 6 minutes or 32k tokens. Plan so that *measuring* those failures comes first, and so that shipping no adapter is an acceptable outcome **[inference]**.

**Statistics caveat.** With 129 dev tasks, one run at about 30–50% resolve has a standard error of about 4–4.4 points (√(p(1−p)/129)). A +3 gain is invisible in a single run. Use **3 runs per configuration** (T > 0) or a paired per-task comparison (McNemar on flips), and report the empty-patch, loop and timeout rates alongside the resolve rate **[inference]**.

### Phase 0 (week 1): baseline and failure census. No training yet.
- Run the current agent on the 129 dev tasks, 3 seeds, on the exact INT4 vLLM stack. Log for each task:
  - resolved;
  - empty patch;
  - rejected `edit_file` (SEARCH not found);
  - invalid tool call;
  - stuck-in-loop (same action three times, SWE-Gym definition);
  - hit the time or context limit;
  - number of turns and tokens used.
- **Decision gate.** If more than half of the failures are format, loop or limit failures, SFT has something to fix. If most failures are "wrong fix after a sensible trajectory", SFT on self-data will help little. In that case put effort into scaffold selection (regression-test gate) and localization tools.
- Verify end to end that a dummy LoRA loads and behaves deterministically on the served W4A16 stack. The known vLLM LoRA-on-compressed-tensors issues are covered in `02_training_open_models.md`.

### Phase 1 (weeks 1–3): environments from public repos (SWE-smith-style, teacher-free)
- **Repos.**
  - 60–120 permissive Python repos with pytest suites, weighted toward our domains: web/ASGI/HTTP, CLI and terminal rendering, parsing/validation.
  - Candidate sources: the SWE-smith list (starlette, h11, click, flask, jinja, marshmallow, pydantic, tornado, bottle, graphene, gunicorn, pygments, prettytable, …) plus others such as typer, uvicorn, httpcore, textual, attrs.
  - **Exclude fastapi, rich, requests and httpx** so that the 129 dev tasks stay a true held-out set.
  - Also consider excluding direct forks or vendored copies of those four **[judgement]**.
- **Environments.** One Docker image per repo at HEAD, accepted when more than 80% of tests pass. The install is done by Gemma 4 in our own scaffold, followed by manual review (SWE-smith: about 7 minutes per repo). Cap the test-run time at about 2 minutes per validation. Expected storage is about 2.3 GB per image (SWE-smith: 290 GB for 125), so about 150–250 GB total.
- **Tasks**, cheapest first:
  1. **Procedural AST bugs** (all 13 operators except shuffle-methods; complexity filters; likelihood < 1). $0, about 40% yield, zero LLM involvement, so rules-proof.
  2. **LM Rewrite with Gemma 4** (blank a function body and reimplement from the file context). About 35% yield in SWE-smith with o3-mini. Gemma's yield is unknown.
  3. **PR Mirror with Gemma 4** (revert merged PRs from 2023 onwards touching ≤ 8 files). Best training value (9.2) and the closest match to our PR-described tasks, including features.
  4. **R2E-style commit tasks**, optional, for *feature* coverage: commits within R2E's size filters (≤ 5 files, ≤ 100 lines, ≤ 2,000-character patch) that come with their own tests.
  5. **Combine** 2–4 validated bugs for multi-function tasks.
  - Skip LM Modify, which was the worst training data.
  - Validation for every task: at least one previously passing test must fail.
- **Problem statements.** Gemma 4 backtranslation from the diff, the output of one failing test and the test source.
  - Style it as a **PR title plus description**: our test register. Use real PR descriptions *from the training repos* as style demonstrations, not the dev set.
  - Never name the failing tests. Do not describe the fix. Include a reproduction snippet only sometimes, since real PR descriptions often lack one **[inference]**.
- Target 3–6k validated tasks over at least 60 repos. Do not chase 50k.
- Optional public tasks: SWE-Gym (real issues and tests, no LLM content, but 6 TB of images, so pick a subset) and R2E-Gym-Subset. The public SWE-smith tasks are fine to use if the organizer allows LLM-generated task text; otherwise regenerate their issues with Gemma 4.

### Phase 2 (weeks 2–5): self-generated rollouts in our exact scaffold
- Run the **exact ADK agent, tools, system prompt and served INT4 model** so the data is on-policy for the deployed stack. Use the same limits as the test: about 6 minutes wall-clock, 32k tokens, and a step cap slightly generous relative to the median successful run.
- **Temperature and samples.** SWE-Gym RFT used 30 samples at T = 1.0 on a small set; SWE-Gym OpenHands used 6 at T = 0.5. Recommendation: 4 rollouts per task, T ∈ {0.6, 1.0}, and a greedy run on a subset.
- **Budget [inference, to be measured in week 1].** One H100 serving 31B W4A16 with 16–32 concurrent rollouts plus sandboxed test execution plausibly completes on the order of 100–300 rollouts per hour. That gives 5–15k rollouts over 2–3 GPU-days, enough for 4 × 3k tasks.
- **Filtering:**
  1. Resolved by the task's F2P tests with P2P tests still passing.
  2. Cap at 2 per task, preferring fewer turns.
  3. Drop tasks solved by all 4 rollouts, or keep at most 1 trajectory from them (the easy-data bias).
  4. Drop trajectories that hit the time, context or step limit, even if they resolved.
  5. Drop trajectories with a looping stretch (same call three times or more).
  6. Drop trajectories whose edits were never followed by a test or reproduction run **[inference]**.
- Target **800–2,000 successful trajectories from at least 60 repos**. R2E: 14B saturates at about 800. SWE-smith: large gains up to 1.6k even at 32B.
- **Hard-task harvesting (teacher-free, optional).** For tasks with 0/4 successes, rerun with a *hint*: the name of the failing test or the file to edit, not the diff. Keep resolved runs, strip the hint and drop runs whose first edit precedes any read of that file. Cap these at at most 20% of the data. This is SWE-RL's GT-guided synthesis adapted to agents and is **untested for agentic data, so ablate it**.
- **Teacher path, only if the ruling allows it.** Replace or augment step 2 with teacher rollouts in *our* scaffold format, or convert public trajectory sets (SWE-smith 5k, R2E 3.3k, SWE-Gym 491) into our exact tool-call format. SWE-smith says unconverted trajectories "do not work". Keep it as a separate adapter so it can be dropped.

### Phase 3 (weeks 4–7): LoRA SFT, main-agent adapter
- **Target format.** Render each trajectory with the *serving* Gemma 4 chat template, native tool-call tokens and thought channel. Compute loss on assistant turns only: thoughts plus tool calls (R2E: thoughts +4 points). Mask system, user and tool-observation tokens.
  - The papers never state their masking. Assistant-only is standard and we should verify it in the trainer **[inference]**.
  - If the scaffold elides old observations (SWE-smith keeps the last 5 tool outputs), train on the *same elided* context that inference sees.
- **LoRA settings [inference; anchored on SWE-Gym's r = 64 / 5e-4 32B LoRA and R2E's 2 epochs / warmup 0.1]:**
  - All linear layers of the text tower; r = 32–64 (max 128); alpha = r to 2r.
  - lr 1e-4 as the default, sweeping {5e-5, 1e-4, 2e-4}; cosine schedule, warmup 0.05–0.1.
  - **2 epochs** (R2E), not 5, because the data is self-generated and small. Effective batch 8–16 sequences.
  - Packing off, or with document masking. Max sequence 32k.
- **Compute.** About 1–2k trajectories × about 15–20k tokens is roughly 20–40M tokens per epoch. That is on the order of hours per epoch on one H100 with gradient checkpointing (QLoRA or bf16), so training is not the bottleneck; rollouts are **[inference]**.
- **Evaluation.** Every checkpoint is served on the real vLLM INT4 stack and run on the 129 dev tasks, 3 seeds, compared per task against no-adapter. Also track empty-patch, loop, timeout and edit-rejection rates. **Ship only if the paired improvement is consistent across seeds.**

### Phase 4 (weeks 6–8): second RFT round and cheap selection
- **RFT round 2.** Sample with the adapter on tasks that were unsolved or rarely solved, add the new successes (cap 2) and **retrain from base on the union**. Do not continue-train on only the new data. Watch for the SWE-Gym failure: 15.3 → 8.7 when on-policy data was mixed in. **Stop after 2 rounds**, since SWE-Gym Table 4 saturated.
- **Scaffold-side selection, no training.** Before `submit_patch`, run the repo's existing tests that touch the edited modules. If new failures appear, keep iterating. This is R2E's regression filter as a guardrail; it was worth +4.5 inside their hybrid.
- **Optional adapters**, only if multiple candidates fit in 6 minutes:
  - A **verifier adapter**: YES/NO on (PR text, compressed trajectory without the final self-assessment, diff). Trained on balanced resolved and unresolved self-rollouts from Phase 2. LoRA is fine (SWE-Gym: LoRA > full).
  - A **reproduction-test-writer adapter**: tests kept only if they fail before and pass after the gold patch.
  - Expected gain at k = 2–4: +1.6 to +5.3 (SWE-Gym Fig. 3), with the caveat that time may not allow k > 1.

### Phase 5 (week 9): freeze
- Final adapter or adapters, re-verified on a clean serving image, with no training in the last week.
- Keep the no-adapter configuration as the fallback.

### Stretch goal (skip unless ahead of schedule)
- SWE-RL-style single-turn GRPO on the edit subtask (search/replace, similarity reward, LoRA). Budget at least several GPU-days for about 100 steps; the published run was about 16k H100-hours. There is no evidence at our scale.

### What does not fit our budget
- Full-parameter FT of 31B.
- Multi-turn online RL (SWE-RL scale: 512 GPUs).
- 17k-attempt expert collection.
- 6 TB SWE-Gym images in full.
- Best@16–26 test-time selection within 6 minutes.
- Separate verifier models (only LoRA slots on one base).

### Risks
1. **The self-RFT gain is not there** for a strong base. This is the most likely failure: the only agentic teacher-free result in the papers is negative. Mitigation: the Phase 0 gate, a per-task paired evaluation, and shipping nothing if there is no gain.
2. **Easy-task bias.** Synthetic procedural bugs are easy (difficulty 3.6), which pushes the data toward trivial fixes. Mitigation: caps, dropping all-solved tasks, weighting toward PR Mirror, LM Rewrite and Combine.
3. **Distribution mismatch.** Break-then-restore bugs differ from PR feature work described in PR text. Mitigation: PR Mirror and commit backtranslation, PR-style problem statements.
4. **Hint leakage** in hint-assisted trajectories teaches guessing. Mitigation: a cap, filters and an ablation.
5. **Format and template drift** between training rendering and the vLLM gemma4 parser. SWE-smith: the wrong format "does not work".
6. **INT4 serving vs bf16 training.** The LoRA may behave differently on W4A16. Only FP8 "minimal effect" evidence exists (SWE-Gym p. 15). Mitigation: evaluate only on the served stack.
7. **Overfitting to the dev repos** if any of fastapi/rich/requests/httpx leak into training. Specialization inflates the target repo by 7–9 points (SWE-smith SymPy), which would give a misleadingly high dev score.
8. **Rules.** Gemma-4-generated data is teacher-free. Public task sets whose issue text was written by proprietary LLMs (SWE-smith, possibly R2E-Gym) are a grey zone. Teacher trajectories are pending the ruling.
