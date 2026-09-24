# Open SWE models: Skywork-SWE, SWE-Fixer, Lingma SWE-GPT (full-text read)

All three papers were read in full, appendices included, from plain-text extractions of the PDFs.
Page numbers ("p. N") count the `=== PAGE ===` separators from 1. For these files that matches the printed page numbers.
Every number below was read in the text. **[inferred]** marks our own arithmetic or interpretation. **[uncertain]** marks a figure value whose mapping from the extracted text is ambiguous.

Our constraints, restated as the yardstick:
- Gemma 4 31B IT served INT4 (W4A16) on vLLM, with a 32,768-token context
- at most 8 LoRA adapters, rank ≤ 128, < 3 GiB in total
- an ADK tool loop (bash, read_file, search/replace edit_file, …) plus an optional read-only analyzer sub-agent
- about 120 hidden Python tasks from private repos, with PR-text prompts and about 6 minutes per task
- 1 GPU (80 GB) for about 9 weeks
- distillation from proprietary models not yet ruled on

---

## 1. Skywork-SWE: Unveiling Data Scaling Laws for Software Engineering in LLMs (arXiv 2506.19290, June 2025)

### 1.1 Five-line summary
1. It is an automated three-stage pipeline:
   - (A) GitHub repo and PR collection with pre-filtering
   - (B) a unified environment config, 3-level Docker images and execution validation (FAIL_TO_PASS must be non-empty)
   - (C) proprietary-model rollouts in OpenHands v0.32.0, keeping only trajectories whose final patch passes all tests
2. Output: 10,169 validated Python task instances from 2,531 repos, each with its own Docker image, plus 8,209 successful multi-turn trajectories.
3. Full SFT of Qwen2.5-Coder-32B-Instruct on those trajectories reaches 38.0% pass@1 on SWE-bench Verified in OpenHands. Best-of-8 with the OpenHands critic reaches 47.0%.
4. Headline claim: resolve rate grows log-linearly with the number of trajectories and shows "no signs of saturation" at 8,209.
5. Practical lessons:
   - repo-level leakage control
   - disk cost of images, handled by batched build → rollout → validate → delete
   - scaffold version sensitivity
   - 32K context is exceeded after about 50 turns

### 1.2 Numbers that matter

**Data funnel (Fig. 3, p. 7; text p. 6–7, p. 10)**

| Step | Kept | Dropped | Page |
| --- | --- | --- | --- |
| Repo metadata scraped (by stars, SWE-bench Verified repos excluded) | 151,472 → 8,472 with all required fields (5.59%) | 143,000 (94.41%) | p. 6–7 |
| PRs: merged, linked to an issue by "closes/fixes/resolves #", modifies a test file | 146,568 task instances | – | p. 7 |
| Install at base_commit with the default commands | 23,389 (15.96%) | 123,179 (84.04%) | p. 7 |
| Execution validation (empty vs gold test run, FAIL_TO_PASS ≠ ∅) | **10,169 (6.94%)** | 13,220 | p. 10 |
| Trajectories that pass all tests (8 proprietary models, ≤100 turns) | 8,447 cumulative → **8,209** after a format-consistency filter | – | p. 13, Table 4 p. 15 |

**Environment**
- The unified config is Python 3.9, requirements.txt, pytest/hypothesis/mock/setuptools, fallback `pip install -e .[test]/[tests]/[dev]`, and apt make/gcc/g++/pkg-config (Fig. 4, p. 8).
- Images are 3-level: base (Ubuntu 22.04 + Miniconda) → env (conda py3.9 + requirements) → instance (clone, checkout, editable install) (Fig. 5, p. 9).
- An image is about 1.2 GB on average, about 11.9 TB in total (p. 10).
- The 500 SWE-bench Verified images alone need about 1,000 GB (p. 18).

**Dataset statistics (Table 2, p. 10; Figs. 7–8, p. 11–12)**
- Issue text averages 140.3 words (SWE-bench Verified: 189.3).
- Gold patch averages:
  - 2.5 files
  - 2.3 functions
  - 6.0 hunks
  - 74.2 lines (Verified: 1.2 files and 14.3 lines)
- There are 10.2 FAIL_TO_PASS and 86.2 PASS_TO_PASS tests per instance on average.
- Edit spread:
  - 41.6% of instances edit 1 file, and more than 80% edit 3 files or fewer
  - 64.7% touch fewer than 2 functions
  - 70.3% change fewer than 50 lines
- More than 89.5% of instances are from 2018–2024 (p. 11).
- **Internal inconsistency:** p. 11 says "450 repositories … account for over 66% of all instances, whereas the remaining 9,719 repositories contribute less than 34%" and "more than 9,000 repositories contain fewer than three instances". This conflicts with the stated total of 2,531 repos. The number is probably instance-related, but we treat it as **unreliable**.

**Trajectory yield by teacher (Table 4, p. 15; OpenHands, ≤100 turns)**

| Teacher | Resolve rate on the Skywork set | Successful trajectories |
| --- | --- | --- |
| Gemini-2.5-Pro, T=0 | 20.23% | 1,269 |
| GPT-4.1, T=0 | 18.54% | 142 |
| DeepSeek-V3-0324 | 17.49% (T=0), 17.10% (T=1) | 684 + 631 |
| o3-mini | 15.94% | 1,908 |
| DeepSeek-V3 | 12.92% (T=0), 12.18% (T=1) | 1,071 + 760 |
| Doubao-1.5-Thinking-Pro | 10.60% | 23 |
| Qwen-2.5-Max | 8.29% (T=0), 6.38% (T=0.5), 8.32% (T=1) | 717 + 153 + 520 |
| Gemini-2.0-Flash | 5.59% (T=0), 3.63% (T=1) | 482 + 87 |

The paper says it plainly (p. 16): "Data collection efficiency for SWE tasks is low." Even the best teacher solves only about 1 in 5 tasks.

**Training (p. 13)**
- TorchTune on 8×H800 for 12 hours
- 3 epochs
- AdamW, weight decay 0.01, cosine schedule, peak LR 5e-5
- base model Qwen2.5-Coder-32B-Instruct
- The model supports 32,768 tokens. Trajectories longer than about 50 turns may exceed 32K (p. 18). Sequence parallelism would be needed for 128K.
- LoRA vs full fine-tune is **not stated**. The wording implies a full fine-tune **[uncertain]**.

**Data scaling curve (Fig. 1, p. 2; text p. 16)**: pass@1 on SWE-bench Verified vs number of training trajectories

| N_traj | 0 (base) | 125 | 250 | 500 | 1000 | 2000 | 4000 | 6000 | 8000 (8,209) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Resolved % | 6.4 | 10.8 | 16.1 | 18.4 | 20.8 | 25.2 | 28.8 | 32.0 | 38.0 |

- The paper calls the trend "a clear log-linear trend" (p. 16) with "no signs of saturation at 8,209" (Fig. 1 caption, p. 2).
- **[inferred]** Gain per doubling:
  - 1K→2K: +4.4
  - 2K→4K: +3.6
  - 4K→8K: +9.2
  - average from 1K to 8K: about +5.7 points per doubling
- **[inferred]** The last step (6K→8K: +6.0) sits above the earlier log-linear pace. That makes the "no saturation" claim rest on a single point. It could also be noise or a data-mix effect (later data came from stronger teachers, Table 4 note p. 15). The paper does not report seeds or variance.
- Crossovers (p. 16): it beats SWE-Dev-32B at 2,000 trajectories, OpenHands-LM-32B-v0.1 at 6,000 and SWE-Agent-LM-32B at 8,000.
- **Baseline to keep in mind:** the 6.4% start is Qwen2.5-Coder-32B-Instruct *untrained* in OpenHands (Table 3, p. 14). Much of the early gain is adaptation to the scaffold and format.
- Fig. 1 bottom (p. 2) shows **Gemma-3 27B at 10.2%** in OpenHands.

**Results (Table 3, p. 14)**
- Skywork-SWE-32B: 38.0; with test-time scaling (TTS): 47.0.
- Other 32B models: SWE-smith-LM-32B 40.2 (SWE-agent scaffold), SWE-Dev-32B 36.6, SWE-Gym-32B 20.6.
- Devstral 24B: 46.8. SWE-Fixer-72B: 32.8. DeepSeek-V3-0324 in OpenHands: 38.8.
- The text (p. 15) claims +6.8 points over SWE-smith-LM-32B "under the same LLM backbone". That appears to compare against the 31.2/32.2 figure in Fig. 1, not the 40.2 in Table 3 **[uncertain; the paper is inconsistent here]**.

**Test-time scaling (Fig. 9, p. 17; text p. 16–17)**
- Best-of-N with the critic: N=1 38.0, N=2 42.4, N=4 43.2, N=6 45.2, N=8 47.0.
- Max turns: 10 → 28.2, 25 → 32.8, 50 → 35.4, 75 → 37.0, 100 → 38.0.
  - 10→25 turns gives +4.6; 75→100 gives only +1.0.

### 1.3 Design choices worth copying (localize → edit, small context, per-stage LoRA)
- **Execution-validated SFT data: keep only trajectories whose final patch passes all tests** (p. 12–13). This is the cleanest filter available and it needs no teacher if the student generates the rollouts.
- **The empty/gold two-run validation for FAIL_TO_PASS and PASS_TO_PASS** (p. 10). Copy it to build our own local validation set from open repos.
- **One generic environment config plus fallback extras**, accepting about 7% yield (p. 8, p. 17). This is cheap, and a low yield is fine when the raw pool is large.
- **Batched build → rollout → validate → delete** (p. 18). This is necessary with our disk budget.
- **Repo-disjoint splits.** The paper warns that training and testing on PRs from the same repo inflates results (p. 17). The hidden test uses private repos, so our local validation must use repos absent from training.
- **Turn-budget evidence** (Fig. 9b, p. 17): 25 turns already reach 32.8 of 38.0. Given about 6 minutes and 32K context, train on trajectories of **≤ about 30–40 turns** and filter out long ones. The paper itself notes >50 turns overflow 32K (p. 18).
- **Train and evaluate on exactly the same scaffold version and prompts.** Different OpenHands versions "can lead to substantial performance differences" (p. 18). For us: the SFT data must use our ADK tool schema and system prompt byte for byte.

### 1.4 Transfer to us
- **Scaling expectation.** Gains are log-linear from 125 to 8K trajectories (Fig. 1, p. 2). About 1K trajectories took a weak starter from 6.4 to 20.8. **[inferred]** Gemma 4 31B starts much higher, so absolute gains per doubling will likely be smaller (compare Lingma below: the strong base gained only +4.8). Still, a few hundred to about 2K verified trajectories is the useful range for us.
- **Teacher dependence.** All 8,209 trajectories come from proprietary or large open teachers (Table 4, p. 15). If distillation is disallowed, only the *method* transfers: student self-rollouts plus test filtering, which is rejection-sampling SFT. Some teachers are open-weight (DeepSeek-V3/V3-0324, Qwen-2.5-Max is API-only). Whether open-weight teachers count as "distillation from proprietary models" is a question for the organizer ruling.
- **Leakage.** Exclude any evaluation repos from training and keep repo-disjoint dev sets (p. 6, p. 17).
- **Problem-statement mismatch [our note].** Skywork uses issue text (140 words, p. 10). Our hidden prompts are PR titles and descriptions. When building data, use the PR title and body as the prompt, or mix both.
- **Does not fit our budget:**
  - 11.9 TB of images (p. 10)
  - about 8.4K successful teacher rollouts at 5–20% yield, which means roughly 50K+ rollouts **[inferred from Table 4]**
  - 8×H800 for 12 hours of full fine-tuning at 32K (p. 13); on a single 80 GB GPU with QLoRA this would be roughly an order of magnitude slower **[inferred]**
  - Best-of-8 with a trained critic (p. 13): 8× compute breaks the 6-minute budget, and no critic is available

---

## 2. SWE-Fixer: Training Open-Source LLMs for Effective and Efficient GitHub Issue Resolution (arXiv 2501.05040v3, May 2025)

### 2.1 Five-line summary
1. A two-call pipeline with no agent loop:
   - (1) BM25 retrieves the top-30 files, and a fine-tuned **7B retriever** reads *file skeletons* and outputs the files to edit
   - (2) a fine-tuned **72B editor** reads the full content of those files, with line numbers, and outputs reasoning plus a list of {file, original snippet, edited snippet}
2. Trained on SWE-Fixer-Train-110K, real GitHub issue/PR pairs with **no execution environment**: 80K retrieval instances and 70K editing instances with GPT-4o "rationalized" chain-of-thought (CoT).
3. Results: 30.2% on Verified and 22.0% on Lite; with PASS_TO_PASS (P2P) regression-test filtering, 32.8% and 24.7%.
4. The editor is identified as the bottleneck. With gold files as input it reaches only about 20–27% on Lite, while the retriever reaches about 70% precision and recall.
5. Ablations cover skeletons vs full content, 32K vs 64K, line numbers, readme, fine-grained retrieval, CoT vs direct, and data scaling from 10K to 70K.

### 2.2 Numbers that matter

**Data (App. A, p. 11–12; Sec. 5.2, p. 5–6)**
- Python repos with more than 100 PRs. Crawled via GitHub *events* instead of the SWE-bench string-match script, which "has a large chance to miss out many instances" (p. 11).
- 2.3K repos and 331K raw instances, with SWE-bench repos excluded (p. 11).
- A 140K sample → drop unparseable patches → drop instances that edit more than 3 non-test files → **110K** (p. 12).
- Raw statistics: 54.7% edit 1 file, about 80% edit 3 or fewer, 73.7% change 0–99 lines (p. 11–12).
- Retrieval set: drop instances whose gold files are not in the BM25 top-30 or that exceed 64K → **80K** (p. 5–6).
- Editing set: **70K** sampled, "due to computational resource constraints and API limits", with CoT added (p. 6).
- Ablation set: SWE-Fixer-Train-10K, 200 repos × 50 instances (p. 6).
- Table 1 of Skywork (p. 3) notes that SWE-Fixer's data (115,406 instances, 856 repos) has **no executable environment and no verified tests**.

**Model and training (p. 5)**
- Qwen2.5 *base* models: 7B retriever and 72B editor.
- 96×A800 with xtuner-lite, global batch 96, 64K context.
- Training uses JsonTuning: structured JSON input and output (p. 5, Fig. 2 p. 4).
- LoRA vs full fine-tune is **not stated [uncertain; likely full]**.

**CoT construction (p. 5; prompts in App. F, p. 14–15)**
- GPT-4o is given the gold patch and asked to write reasoning "as if unaware of the correct answer" (the STaR-style rationalization).
- This is used because rejection sampling is impossible without execution.
- The reasoning template is: issue analysis → task decomposition → code localization and editing, with line numbers in the original snippet and none in the edit.

**Main results (Table 1, p. 6; Table 2, p. 7)**

| System | Verified | Lite | Model calls |
| --- | --- | --- | --- |
| SWE-Fixer-72B | 30.2 | 22.0 | 2 |
| + P2P filtering | 32.8 | 24.7 | 2 (plus resampling) |
| SWE-SynInfer / Lingma-72B | 30.2 | 22.0 | ≥ 6 |
| SWE-Gym-32B Best@1 | 20.6 | 15.3 | about 29 on average |
| SWE-Gym-32B Best@8 + verifier | 29.8 | 26.0 | – |
| Agentless + GPT-4o | 38.8 | 32.0 | – |

- P2P resampling uses greedy decoding first, then T=0.7.
- Average attempts on instances that eventually pass: **1.15 on Lite and 6.73 on Verified** (App. C, p. 12).

**Retrieval stage (Table 3, p. 7; SWE-Bench Lite, Qwen2.5-7B)**

| Setting | Precision | Recall |
| --- | --- | --- |
| BM25 top-3 | 18.9 | 56.7 |
| BM25 top-30 (the candidate ceiling) | 2.9 | **86.7** |
| Trained on 10K, base setting (64K, readme + skeletons of 30 files) | 65.4 | 67.3 |
| − readme | 65.2 | 66.7 |
| **32K context limit** | 64.3 (−1.1) | 64.7 (−2.6) |
| + full file content instead of skeletons | 59.7 (−5.7) | 60.3 (−7.0) |
| Trained on 80K | 68.5 | 69.0 |
| 80K + 100K editing data, no CoT (default) | **69.4** | **69.7** |

- Skeleton format (p. 4; App. G p. 16):
  - module docstring
  - class headers, docstrings and method *signatures*
  - functions with only the name plus their first and last 5 lines
- Retrieving class and function names as well hurts the whole pipeline (Table 5, p. 12): P/R 54.0/56.0, resolve 16.3 → 15.7.

**Editing stage (Table 4, p. 8; gold files as input, Qwen2.5-72B, 10K data, Lite)**
- Default (full file content with line numbers): **20.0**
- Class and function content only: 18.0 (−2.0)
- Adding the readme: 19.0 (−1.0)
- **Removing line numbers: 14.0 (−6.0)**

**Editing scaling (Fig. 3, p. 8; Lite, gold files; training sizes 10K / 30K / 70K)**
- Values are read from the extracted labels, and the series mapping is **[uncertain]**. It is consistent with the text on p. 8–9.
  - Qwen2.5-72B CoT: 23.0 / 26.3 / **27.3**
  - Qwen2.5-72B direct: 20.0 / 21.7 / 26.3
  - Qwen2.5-Coder-32B CoT: 20.7 / 23.0 / 25.7
  - Qwen2.5-Coder-32B direct: 16.7 / 19.7 / 25.7
  - Llama-3.1-70B CoT: 22.0 / 21.3 / 21.7 (flat; "may lack sufficient capacity")
  - Llama-3.1-70B direct: 18.3 / 19.0 / 21.7
- Text (p. 8–9):
  - Direct training improves steadily, and "stronger models exhibit steeper scaling".
  - The 32B coder overtakes Llama-70B as data grows.
  - There are "no clear signs of plateauing" at 70K.
  - CoT beats direct for the Qwen models, and "the gap narrows" with more data.

**Pipeline decomposition [inferred]**
- Retriever recall is about 70%, and the gold-file editor about 26–27% at full data. The end-to-end result is 22.0% on Lite.
- Losses at *both* stages matter. The paper blames the editor (p. 4, p. 8), but a perfect retriever would add at most a few points over 22.0 unless the editor improves.

**Post-processing (App. B, p. 12)**
- Try T=0 first, then T=0.7, with at most 5 attempts.
- An output is rejected if:
  - the JSON is invalid
  - the original snippet is not found in the file
  - the edit fails a syntax check
  - existing test files fail

### 2.3 Design choices worth copying
- **Search/replace-style edit output, with line numbers on the input only** (p. 4, App. H p. 17). This matches our `edit_file(search, replace)` tool almost exactly.
  - Show line numbers in `read_file` output (−6.0 without them, Table 4).
  - Never ask the model to output line numbers or unified diffs.
- **Skeletons for localization, full content for editing.**
  - Skeletons beat full content for retrieval by 5.7 precision and 7.0 recall (Table 3).
  - Class/function-only context hurts editing by 2 points (Table 4).
  - This maps directly to our two stages: the analyzer sub-agent works on skeletons and graph tools, and the coder reads full, line-numbered regions of the chosen files.
- **The localizer should hand off files, not force fine-grained targets.** Making the retriever also predict classes and functions cost 0.6 resolve (Table 5, p. 12). Pass function names as *hints* at most.
- **32K is enough for retrieval.** Going from 64K to 32K cost only 1.1 precision and 2.6 recall (Table 3). This is directly reassuring for our context size.
- **Multi-task data helps the localizer.** Adding 100K editing examples to retriever training gave +0.9 precision and +0.7 recall (Table 3). If we train separate adapters, mix some editing data into the localizer adapter, or test a single shared adapter against two.
- **Teacher-free editor data.** "Direct" training (issue + gold files → gold edit, no CoT) needs no teacher and scales with data (Fig. 3). CoT through rationalization adds about 3–4 points at 10–30K and less at 70K.
- **Regression-test (P2P) filtering and resampling:** +2.6 on Verified (Table 1). In our loop this becomes a prompt rule: run the repo's existing tests near the edited module before `submit_patch`.
- **Validity-driven retries:** a snippet not found or a syntax error triggers a retry (App. B). Our tool errors already give this feedback. SFT data should contain examples of recovering from `edit_file` "search string not found".

### 2.4 Transfer to us
- **Localizer adapter from free labels.** Labels are the non-test files in the gold PR. The input is a skeleton or graph view plus the PR text. The retrieval data needs no execution and no teacher (p. 5–6), so it is cheap to produce at 10K+ scale.
  - Caveat: our analyzer is an *agent* using tools, not a one-shot classifier.
  - **[our proposal]** Either (a) have the analyzer call one "list candidate files + skeletons" step and then answer in one shot, SWE-Fixer style, or (b) build synthetic tool trajectories: search → skeleton view → final answer = gold files.
- **Editor adapter.** Build gold-patch → search/replace training data, with no teacher, from PRs that edit ≤ 3 files (p. 12). To fit our ADK loop, render it as a short tool trajectory: `read_file` (line-numbered) → `edit_file(search=original, replace=edited)` → `submit_patch` **[our proposal; this data teaches editing, not exploration]**.
- **Scaling signal for a 30B-class model.** Qwen2.5-Coder-32B editing keeps improving from 10K to 70K (16.7 → 25.7 direct, Fig. 3 [uncertain mapping]). That is 7–9 points per roughly 7× more data, so the editor benefits from volume. Gold-patch data is cheap, so volume is feasible here.
- **Does not fit:**
  - a 72B editor, 96×A800 and 64K context (p. 5)
  - 70K GPT-4o CoT generations, if distillation is disallowed (p. 5–6)
  - single-shot two-call inference that puts whole files in context (they allow 64K; our 32K minus output reserve holds far less)
  - the "all retrieved files in full" editor input (p. 4) must become targeted reads for us

---

## 3. Lingma SWE-GPT: An Open Development-Process-Centric Language Model for Automated Software Improvement (arXiv 2411.00622v1, Nov 2024)

### 3.1 Five-line summary
1. Trains Qwen2.5-72B-Instruct and Qwen2.5-Coder-7B on **development-process trajectories**, with CoT and an action at each step, across three stages:
   - Repository Understanding (tree → pick N=5 files → skeleton "code compressor" → plan)
   - Fault Localization (AST search APIs, reflection after each observation, ≤5 iterations)
   - Patch Generation (write, replace, lint and `git apply` checks, ≤3 retries)
2. This inference and data-synthesis scaffold is **SWESynInfer**, an extension of AutoCodeRover.
3. Data: about 90K merged PRs from about 4K repos, with no test execution. Synthetic trajectories are filtered by **similarity to the real PR**: a Jaccard score on fault locations ≥ 0.6, and n-gram or CodeBLEU patch similarity ≥ 0.5. Localization-only prefixes are kept when the patch misses.
4. Iterative self-improvement:
   - the first data comes from GPT-4o
   - then model-generated data
   - a curriculum that accumulates unsolved problems
   - each round restarts from the original checkpoint, STaR-style
5. Results: 72B reaches 30.2% on Verified and 22.0% on Lite; 7B reaches 18.2% and 12.0%. File-level localization is 72.3%, on par with GPT-4o at 72.5%.

### 3.2 Numbers that matter

**Data (p. 6)**
- Repos with at least 50 stars, overlap with SWE-bench removed.
- Merged PRs with closed linked issues, plus codebase snapshots.
- Issue filters:
  - at least 20 characters
  - at most 3 hyperlinks
  - at least 80% English
- PR filters: **1–5 code files modified**, not test-only.
- Result: **about 90,000 PRs from 4,000 repos**.
- The number of final synthesized training trajectories is **not reported**.

**Rejection sampling (p. 8–9; Algorithm 1, p. 9)**
- Gold locations come from AST mapping of the PR diff to functions and classes, or ±3 lines for global code.
- Keep the full trajectory if Jaccard ≥ m1 **and** patch similarity ≥ m2. Keep **only the localization steps** if Jaccard ≥ m1 but the patch is dissimilar.
- m1 = 0.6 and m2 = 0.5 (p. 11).
- Patches are normalized first (whitespace and comments), following Agentless (p. 9).
- The data is sorted by PR timestamp "to prevent data leakage" (Alg. 1, line 1, p. 9).

**Iterative training (p. 10–11)**
- Maximum-likelihood training on (CoT + action) given the observation (Alg. 1, line 29).
- Curriculum: "accumulate problems that the current version of the model fails to solve and incrementally incorporate them".
- Each iteration **re-initializes from the original checkpoint M**, to avoid locking in early low-quality data.
- Schedule:
  - 90 iterations in total
  - **GPT-4o generates the data for the first 10 iterations**
  - synthesized data is refreshed every 10 iterations
- **[inferred/uncertain]** "Iteration" appears to mean a training step or chunk. That gives about 9 synthesis rounds, not 90 full retrains.
- **The paper reports no per-round or per-iteration gains, and no ablation of rejection sampling, curriculum or re-initialization.** The benefit of the iterative scheme is therefore *asserted, not measured*.

**Setup (p. 11)**
- 64×A100, global batch 512.
- Inference at T=0.3 with at most 1,024 output tokens per round.
- N=5 files, 5 fault-localization iterations, 3 patch retries.
- Evaluated in the official SWE-bench Docker.
- LoRA vs full fine-tune is **not stated**.

**Results (Table 1, p. 12; Table 2, p. 13; same scaffold for all rows of Table 2)**

| Model in SWESynInfer | Verified | Lite |
| --- | --- | --- |
| Qwen2.5-Coder 7B (*) | 5.80 | 4.33 |
| Llama-3.1-70B-Instruct (*) | 17.20 | 7.00 |
| **Lingma SWE-GPT 7B** | **18.20** | **12.00** |
| Qwen2-72B-Instruct | 20.40 | 13.70 |
| Llama-3.1-405B-Instruct | 24.60 | 15.66 |
| Qwen2.5-72B-Instruct (*) (the 72B base) | 25.40 | 18.00 |
| **Lingma SWE-GPT 72B** | **30.20** | **22.00** |
| GPT-4o | 31.80 | 20.67 |
| Claude 3.5 Sonnet | 35.40 | 23.67 |

- (*) marks models that needed hand-tuned prompts because of JSON-format failures (p. 13–14). For example, Qwen2.5-72B wrapped its output in a ```json fence. The authors warn that these baselines may be *overestimated* (Table 2 note, p. 13).
- **[inferred]** Gain from process SFT over the same-scaffold base:
  - 72B: **+4.8 points** (25.4 → 30.2, "18.90% relative", p. 14)
  - 7B: **+12.4 points** (5.8 → 18.2)
  - The stronger the base, the smaller the gain.
- GPT-4o costs about $390 for 500 Verified tasks, or $0.78 per issue (p. 13).

**Localization (Table 3, p. 16; share of instances where the model's patch touches the gold location)**

| Model | Resolve | Chunk | Function | File |
| --- | --- | --- | --- | --- |
| Lingma 72B run 1 / 2 / 3 | 30.2 / 29.0 / 30.2 | 51.16 / 51.88 / 53.24 | 54.30 / 53.90 / 55.17 | 72.29 / 72.02 / 72.90 |
| Lingma 72B pass@3 | 39.80 | 61.63 | 66.28 | 80.85 |
| Lingma 7B | 18.20 | 39.10 | 42.20 | 58.82 |
| Qwen2.5-72B-Instruct | 25.40 | 42.84 | 45.66 | 61.34 |
| Llama-3.1-70B | 17.20 | 47.81 | 51.01 | 70.67 |
| GPT-4o | 31.80 | 52.18 | 55.68 | 72.49 |
| Claude 3.5 Sonnet | 35.40 | 54.90 | 58.08 | 74.27 |

- The paper finds a "general positive correlation" between localization and resolve rate. Even Claude reaches only about 55% chunk-level localization (p. 16).
- **[inferred]** Training raised Qwen2.5-72B's file-level localization by about 11 points (61.3 → 72.3), which is more than twice its resolve gain. Llama-70B localizes files well (70.7) but resolves poorly (17.2), so localization is necessary but not sufficient.
- **Variance:** three runs gave 30.2, 29.0 and 30.2 (p. 17). pass@3 gave 39.8 (p. 17).
- Complementarity (p. 15): 72B uniquely solves 34 issues, 7B 7, Llama-70B 5 (Fig. 5 is garbled in the extraction; only the text numbers are used).
- The evaluation section says results are reported "with SWE-GPT @3 annotations (i.e., pass@3)" (p. 10), yet Table 1's 30.20 equals run 1 in Table 3. The headline is therefore single-run **[the paper is ambiguous]**.

### 3.3 Design choices worth copying
- **An explicit stage split that matches ours.** Repo understanding plus fault localization (a read-only analyzer) → patch generation (the coder). Stage-tagged trajectories make **per-stage adapters** natural: split each accepted trajectory at the stage boundary. The analyzer adapter trains on the understanding and localization turns; the coder adapter trains on the patch turns, conditioned on the localization summary.
- **Partial-credit localization data.** Keep localization-only prefixes when the location Jaccard is ≥ 0.6 but the patch is wrong (Alg. 1, lines 25–27, p. 9). This is the best idea here for a **localizer adapter**: it multiplies usable localizer data from failed runs and needs no test execution.
- **Filtering without execution, by similarity to the real PR.** Use it for PRs where we cannot build an environment. It is cheaper than Skywork's execution filter, but it is a weaker label: a correct but different fix is rejected, and a similar but wrong one is accepted.
- **Summary and reflection after each observation** in localization (p. 8). This compresses context, which is good for 32K. The analyzer should end with a structured handoff:
  - bug locations as file/class/function
  - root cause
  - plan (the Lingma output format, Fig. 3 p. 7)
- **Lint + apply-check + ≤3 retries** in patch generation (p. 8, p. 11). Our `py_compile` rule already does this; keep failure-recovery turns in the SFT data.
- **Tight per-round output (1,024 tokens) and fixed iteration caps** (p. 11). This suits a 6-minute budget.
- **Re-initialize from the base each round, and time-order the data** (p. 9–10). This is cheap insurance for LoRA self-training: train a fresh LoRA on the accumulated accepted data each round rather than stacking fine-tunes.

### 3.4 Transfer to us
- **Expect modest gains on a strong base.** A 72B instruct model already at 25.4 gained +4.8 (Table 2, p. 13). Gemma 4 31B is a strong base, so plan for single-digit point gains from SFT. The larger wins come from fixing format and tool-protocol failures, which drove the (*) prompt-engineering issues on p. 14.
- **Localization is the lever.** Training moved file-level localization by about 11 points (Table 3, p. 16), and localization correlates with resolve rate. This agrees with our LocAgent note (04) and supports spending a dedicated adapter on the analyzer.
- **Iterative self-training is plausible but unproven here.** No per-round numbers are given (p. 10–11). Treat it as a method to *measure* ourselves, for example 2–3 rounds with a fixed dev set.
- **Evaluation noise.** Run-to-run spread is ±1.2 points on 500 tasks (p. 17). **[inferred]** On 120 tasks at about 30%, the binomial standard error is about 4.2 points, so any change under about 5 points on a 120-task dev set is noise. Use more dev tasks or several seeds.
- **Does not fit:**
  - 64×A100 with batch 512 (p. 11)
  - GPT-4o bootstrap data (p. 11), if distillation is disallowed; the bootstrap would instead be Gemma's own rollouts at base quality
  - a 72B model
  - the AutoCodeRover-style fixed three-stage workflow, which ADK can only approximate declaratively through agent and sub-agent instructions

---

## 4. Cross-paper: evidence on data quantity/quality and pipeline design for a ~30B model

### 4.1 What the evidence says
1. **Quantity helps and has not saturated in any paper.**
   - Skywork: log-linear from 125 to 8K verified trajectories, 6.4 → 38.0 (Fig. 1, p. 2).
   - SWE-Fixer: editing still rising at 70K for Qwen-32B and 72B (Fig. 3, p. 8), and retrieval improving from 10K to 80K (Table 3, p. 7).
   - Caveats: none of the papers reports seeds, and Skywork's "no saturation" rests on its last point.
2. **Quality filters differ in cost and in how strong a label they give.**

   | Filter | Paper | Label strength | Cost |
   | --- | --- | --- | --- |
   | Final patch passes all tests | Skywork (p. 12–13) | strongest | needs Docker envs; about 7% of candidate PRs yield an env (p. 7, 10) |
   | Location Jaccard ≥ 0.6 and patch similarity ≥ 0.5 | Lingma (p. 8–9) | medium | no env needed |
   | Gold patch plus rationalized CoT | SWE-Fixer (p. 5) | exact edit label, no behaviour | no env, but needs a teacher for CoT; "direct" training needs no teacher |

3. **The base model's strength sets the size of the SFT gain.** Weak or unadapted bases gain a lot: Qwen-Coder-32B went 6.4 → 38.0 (Skywork) and Qwen-7B 5.8 → 18.2 (Lingma). A strong instruct base gained +4.8 (Lingma 72B, p. 13). Gemma 4 31B is a strong base, so the first gains will come from **scaffold and format alignment**. Deep capability gains need volumes we cannot generate.
4. **Localization comes before editing, and both matter.**
   - SWE-Fixer: retrieval at about 70% precision and recall with only 32K costing ≤ 2.6 points; gold-file editing about 26–27% on Lite (p. 7–8).
   - Lingma: file localization 72% vs 30% resolve, with localization gains tracking resolve gains (p. 16).
   - Skeletons are the right context for localization; line-numbered full regions are the right context for editing (SWE-Fixer Tables 3–4).
5. **Turn and compute budgets.** Most of the value comes by about 25 turns (Skywork Fig. 9b, p. 17). Two calls can reach 30% on Verified with a 72B editor (SWE-Fixer, p. 7). Resampling with regression tests adds about 2.6 points (SWE-Fixer, p. 6).
6. **Every paper uses a proprietary or large teacher for its first data** (Skywork: all trajectories; SWE-Fixer: CoT; Lingma: first 10 iterations). The teacher-free paths are:
   - self-rollouts with a test filter (Skywork's filter, student-generated)
   - self-rollouts with a similarity filter (Lingma's filter)
   - direct gold-patch SFT (SWE-Fixer "direct")

### 4.2 Recommendation for our setup (Gemma 4 31B, INT4, 32K, ≤ 8 LoRA, 1×80 GB, 9 weeks)
1. **Two adapters, split by stage (Lingma's decomposition, SWE-Fixer's evidence that separate models work):**
   - **Localizer adapter (analyzer sub-agent).**
     - Input: PR text plus the repo tree, skeletons and graph tools.
     - Output: a structured handoff (files, then function hints, root cause, plan).
     - Data: (a) teacher-free gold-file labels from 5–20K real PRs, rendered as short tool trajectories; (b) Lingma-style partial-credit localization prefixes from Gemma's own rollouts (Jaccard ≥ 0.6).
     - Mix in about 10–30% editing data (SWE-Fixer Table 3: +0.9 precision, +0.7 recall).
   - **Editor adapter (coder).**
     - Line-numbered `read_file` → `edit_file(search, replace)` → `py_compile` or tests → `submit_patch`.
     - Data: (a) direct gold-patch edits from PRs that edit ≤ 3 files (teacher-free, scales per SWE-Fixer Fig. 3); (b) execution-verified self-rollouts (Skywork filter) on a small set of repos where we can build an env, including error-recovery turns.
   - If only one adapter is affordable, train one shared adapter on both stage datasets. SWE-Fixer's multi-task result hints at this, but no paper tested one adapter against two. **Measure it.**
2. **Quality over quantity at our scale.**
   - Aim for about 500–2,000 verified self-trajectories (Skywork's curve shows 500–2K is where a weak model gained +12–19 points; our gain will be smaller) plus 5–20K cheap gold-patch and gold-file examples.
   - Filter to ≤ about 30 turns and < about 24K tokens so every example fits our real context. Our 8K output reserve comes from 00_SYNTHESIS.
3. **Data construction details to copy:**
   - repo-disjoint dev split (Skywork p. 17)
   - time-ordering (Lingma p. 9)
   - PR title and body as the prompt, to match the hidden test [ours]
   - PRs editing 1–3 non-test files (SWE-Fixer p. 12, Lingma p. 6)
   - generic env config with fallbacks and a build → rollout → validate → delete cycle (Skywork p. 8, p. 18)
4. **Self-training loop (Lingma p. 10, simplified):** 2–3 rounds. Each round trains a *fresh* LoRA from the base on all accepted data, adds the tasks that are still unsolved to the next round's pool, and evaluates on the fixed dev set. Report each round's delta, because Lingma never did.
5. **Inference-side changes supported by these papers, at zero training cost:**
   - line numbers in reads (SWE-Fixer: −6 points without them)
   - skeleton-first exploration
   - run existing nearby tests before submit (P2P: +2.6)
   - a cap of about 25–40 turns
   - no Best-of-N (the 6-minute budget rules it out)
6. **Does not fit our budget:**
   - full-parameter 32–72B training at 64K
   - TB-scale Docker farms
   - tens of thousands of teacher rollouts
   - critics or verifiers for Best-of-N
   - RL
   - Proprietary-teacher CoT or trajectories stay on hold until the distillation ruling.
7. **Measurement caveat:** a 120-task dev set has a standard error of about 4 points (inferred from the binomial formula; Lingma run spread ±1.2 on 500 tasks, p. 17). Decide between adapters on ≥ 200–300 tasks or several seeds.
8. **Not covered by any of the three papers:** LoRA vs full fine-tuning, INT4 serving of adapters, and per-stage adapters inside one agent. Our design choices on these rest on extrapolation, not on the papers.
