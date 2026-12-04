# Scaffolds and code graphs: Agentless, AutoCodeRover, OpenHands, RepoGraph, CodexGraph

Five full papers, read end to end, including appendices, from the plain-text extractions in the scratchpad.

**Citation convention.** "p. N" counts `=== PAGE ===` separators from 1, so the text before the first separator is p. 1. For all five papers this matches the printed page number.

**Numbers.** Every number below appears in the paper text or in a table the extraction captured. Where the extraction lost a figure, or the paper is ambiguous, the entry is marked **[uncertain]**.

**Our setting.** Every judgement is made against this setup:
- Model: Gemma 4 31B IT, INT4, with 32k total context.
- Agent: a declarative Google ADK config.
- Budget: about 6 minutes per task.
- Tasks: problem statements are PR titles, 59% carry no location hint, and TF-IDF puts the gold file at rank 1 only 34% of the time.
- Graph: the provided graph has only `calls` edges, no async functions and no modules.

---

## 1. Agentless (Xia, Deng, Dunn, Zhang; arXiv 2407.01489v2)

### 1.1 Summary
1. Agentless is a fixed three-phase pipeline with no agent: localization, then repair, then patch validation. The LLM never chooses the next action or uses tools (p. 1–3, Fig. 1 p. 5).
2. **Localization is hierarchical**, narrowing in three steps:
   - repo tree → top-3 files, from an LLM prompt plus embedding retrieval;
   - files → a skeleton of classes and functions → related elements;
   - elements → exact edit locations.

   The last step is sampled 4 times (p. 5–7, 9).
3. **Repair** samples many small **Search/Replace** diffs per location set: 40 patches per issue (p. 7–9).
4. **Validation** has four parts (p. 8–9):
   - The LLM writes reproduction tests with a 3-state printed outcome.
   - Existing regression tests filter the patches.
   - The reproduction tests filter again.
   - A majority vote over AST-normalized patches picks the final one.
5. Results with GPT-4o (p. 10, 18):
   - SWE-bench Lite: 32.00% (96/300), at $0.70 and 78k tokens per issue.
   - SWE-bench Verified: 38.80%.
   - The authors also found that the benchmark contains problems with leaked solutions or too little information, and built SWE-bench Lite-S from the rest (p. 15–16).

### 1.2 Results that matter

**Headline results**
| Result | Where |
| --- | --- |
| Agentless GPT-4o 96/300 (32.00%), $0.70, 78,166 tokens. Correct location: line 35.3%, function 52.0%, file 69.7% | Table 1, p. 10 |
| Baselines in the same table: AutoCodeRover-v2 30.67%, RepoGraph 29.67%, Moatless (Claude 3.5) 26.67%, OpenDevin+CodeAct v1.8 (Claude 3.5) 26.67% at $1.14, SWE-agent (Claude 3.5) 23.00%, AutoCodeRover (GPT-4) 19.00% at $0.45. The RAG baseline scores 2.67–4.33% | Table 1, p. 10 |
| The share of patches editing the correct location "correlates heavily with the solve rate" | p. 11 |

**File-level localization** (Table 2, p. 12). "Contains GT" is the share of problems whose ground-truth location survives the step.
| Method | Contains GT | LoC | Cost |
| --- | --- | --- | --- |
| Prompting (repo tree only) | 78.67% | 3,221 | $0.02 |
| Embedding, no folder filter | 67.67% | – | – |
| Embedding, with folder filter | 70.33% | – | – |
| **Combined** | **81.67%** | 3,424 | $0.06 |

**Related-element step** (Table 2, p. 12)
| Input | Contains GT | LoC | Cost |
| --- | --- | --- | --- |
| Complete file | 53.67% | 778 | $0.15 |
| **Skeleton** | **58.33%** | 698 | $0.02 |

The skeleton is both better and about 7× cheaper. The authors' explanation (p. 13): "LLMs cannot handle long context very well, so providing the entire file contents can confuse the model."

**Edit-location step** (Table 2, p. 12; discussion p. 13)
| Method | Contains GT | LoC | Cost |
| --- | --- | --- | --- |
| Greedy | 50.67% | 189 | $0.06 |
| Direct from file level, skipping the element step | 47.00% | 208 | $0.18 |
| Multi-samples merged | 56.33% | 342 | $0.07 |
| Each of the 4 samples, separately | 48.3–49.7% | 165–213 | – |

**Repair** (Table 3, p. 13)
| Setup | Solved |
| --- | --- |
| Greedy location set, 40 samples | 88 (29.33%) |
| Merged location set, 40 samples | 85 (28.33%) |
| **4 location sets × 10 samples** | **96 (32.00%)** |

Separate location sets beat one merged set because each set gives the model different context.

**Sample count** (Fig. 6, p. 14)
- One greedy patch per location set, 4 patches in total, already solves **80**.
- Performance plateaus at about 40 samples.
- The oracle over all samples is 126 (42.0%), so selection loses about 30 solvable issues.

**Patch selection** (Table 4, p. 14)
| Selection | Solved | Cost |
| --- | --- | --- |
| Majority vote only | 77 (25.67%) | $0.00 |
| + regression tests | 81 (27.00%) | $0.01 |
| + reproduction tests | 96 (32.00%) | $0.25 |

**Reproduction-test quality** (p. 11–12)
- 213 of 300 generated tests print "Issue reproduced" on the original repo.
- Only 94 print "Issue resolved" once the ground-truth patch is applied. So **more than half of the "working" reproduction tests are wrong**.

**Reproduction-test sample count** (Fig. 7, p. 14): with 1 greedy test, 100 issues get a selected test and repair reaches 90 fixes; with 40 samples it reaches 96. Plausible tests barely grow beyond 5 samples.

**Footnote** (p. 9): using SWE-bench's PASS_TO_PASS list as the regression tests would give 98. **Our analogue: knowing which existing tests must keep passing is worth something.**

**Problem classification** (Fig. 8, p. 15–16)
- Description quality: 54.3% include a reproducible example, 8.7% a partial one, 27.0% natural language only, and **10.0% do not have enough information**. Typical gaps are an exact new function name or an exact error string (p. 15).
- Solution in the description: 73.3% none, 7.7% some steps, 9.7% complete steps, 4.3% the exact patch, 5.0% a misleading solution.
- Location information: "around half" give the file. Fewer than 10% give exact lines (p. 16).
- **[uncertain]** The per-bar values of Fig. 8c are garbled in the extraction. The `None` bar at file level appears to be 50.0%.

**SWE-bench Lite-S** (Table 5, p. 17; Table 6, p. 18)
- Lite-S keeps 249 problems. Agentless solves 84 (33.73%) there.
- On SWE-bench Verified it solves 194/500 (38.80%).

**Localization hints decide solve rates** (Fig. 9c, p. 17–18)
- All tools solve most often when the location is given in natural language, next when it comes in a stack trace.
- **Closed-source agents beat Agentless when there is no location clue.** The authors: "an advantage of agent-based tools in solving these more complex problems where they are able to use complex code search tools" (p. 18).
- **This is the regime most of our tasks are in.**

**Reproducible examples** (Fig. 9a, p. 16): agent tools' solve rates drop on problems that include a reproducible example, while Agentless stays high. The reason given is that Agentless turns the issue's example directly into a test.

### 1.3 Method details worth copying

**Configuration** (p. 9)
- Model: gpt-4o-2024-05-13, greedy by default, temperature 0.8 when sampling.
- Localization: top-3 files, unrestricted classes and functions, 4 sampled edit-location sets.
- Repair: ±10 lines of context around each edit location, 10 patches per set (1 greedy + 9 sampled).
- Reproduction tests: 40 samples (1 greedy + 39).
- Embeddings: text-embedding-3-small with 512-token chunks and no overlap.

**Localization steps**
1. **Repo structure format** (p. 6). A tree-like listing (like `tree`) of the folders and files starting at the repo root, indented by depth. The prompt gives this tree plus the issue and asks for "a list of the top N suspicious files that need further inspection or modification".
2. **Irrelevant-folder filter** (p. 6). A second prompt over the same tree asks for "a list of irrelevant folders that do not need to be further inspected". Their files are dropped before embedding. This raises embedding localization from 67.67% to 70.33% and makes it cheaper.
3. **Merge** (p. 6). Keep the "top N most common files localized by both" the prompt and the embedding retrieval.
4. **Skeleton format** (Fig. 2 p. 7, text p. 7):
   - The headers of classes and functions.
   - For classes, the class fields and the method signatures only.
   - Module-level and class-level comments are kept.
   - All suspicious files' skeletons go into **one** prompt, which asks for "a list of related classes and functions that one should examine to fix the provided issue".
5. **Edit locations** (p. 7). Give the full code of those elements and ask for the final edit locations "specified by line numbers, functions, or classes".

**Prompt text.** The paper version we read has **no prompt appendix**; Figs. 1–4 are its only prompt-like material. The quotes in items 1–5 come from the method text.
- **[uncertain, recalled from the public repo `OpenAutoCoder/Agentless`, not from the paper]** The file-level prompt is roughly: "Please look through the following GitHub problem description and Repository structure and provide a list of files that one would need to edit to fix the problem ... return at most 5 files ... ordered by most to least important".
- **[uncertain, same source]** The element prompt asks to "identify all locations that need inspection or editing ... including directly related areas as well as any potentially related global variables, functions, and classes", with each answer given as a class name, a method in a class, a function or a global variable.
- Check both against the repo before quoting them in our prompts.

**Repair format** (Fig. 3 p. 7, text p. 7–8)
- `<<<<<<< SEARCH / ======= / >>>>>>> REPLACE` blocks, the Aider format.
- The rationale: small edits are "more cost-efficient, but also more reliable and accurate (less chances for hallucination)".
- The context given is the location window ±x lines. With several locations, the windows are joined with "...".

**Reproduction test** (Fig. 4 p. 8, text p. 8)
- One complete test file that prints exactly one of three strings:
  - `Issue reproduced`, when the assertion shows the bug;
  - `Issue resolved`, when the assertions pass;
  - `Other issues`, on any unexpected exception.
- Tests are sampled, and only those that print "Issue reproduced" on the original code are kept.
- The kept tests are normalized by removing comments and spaces and normalizing names. The most frequent one becomes the reproduction test.

**Patch selection** (p. 8–9)
1. Run all existing tests. The ones that pass on the original code are the candidate regression tests.
2. The LLM removes the tests "that may be updated/patched during issue fixing".
3. Keep the patches with the fewest regression failures.
4. Of those, keep the patches whose reproduction test prints `Issue resolved`. If none does, fall back to the regression result.
5. Majority vote over normalized patches: parse old and new code to an AST, unparse with docstrings removed, and diff.

**Ablations to remember**
- Skeleton beats the full file for element localization.
- Hierarchical beats direct localization.
- Prompting and embedding retrieval complement each other.
- Separate location sets beat a merged one.
- The reproduction-test filter is the single biggest selection gain, +15 fixes.

### 1.4 Transfer to us (ranked)
1. **A `skeleton` skill script.** It takes file path(s) and prints Agentless's skeleton format: class and def headers with line numbers, class fields, method signatures and module/class comments, capped at about 120 lines per file.
   - Why: `read_file` gives only 150 raw lines and costs about 2.5k tokens; a skeleton of a 1,500-line file costs about 1k tokens and is *more* accurate than full text (58.33% vs 53.67%, Table 2 p. 12).
   - Prompt rule to add: "after grep names a file, skeleton it before reading ranges".
2. **Enforce the hierarchy in the system prompt.** Step 2 (Locate) should be: candidate files, then skeleton, then named functions, then `read_file` of those line ranges only.
   - Skipping the element step costs accuracy and money (47.00% vs 50.67%, $0.18 vs $0.06; Table 2 p. 12, p. 13).
3. **A `repo_tree` skill script for tasks with no hints** (59% of ours).
   - What it prints: a compact tree of the package directories with tests/, docs/ and vendored folders removed, each file with its top-level symbol names. This is Agentless's structure format plus an irrelevant-folder filter done by rules instead of an LLM call.
   - What the model does with it: names its top 3 files, and the prompt cross-checks those against grep and `search_similar_code` hits. That mimics the "combined" 81.67% step (Table 2).
   - Our proxy for the embedding side is `search_similar_code` on a guessed symbol. Unlike Agentless's retriever it cannot take the issue text.
4. **Adopt the 3-state reproduction script** (Fig. 4 p. 8) as the repro template in the prompt. It prints `Issue reproduced` / `Issue resolved` / `Other issues` and lives in /tmp.
   - This removes the ambiguity of "did my repro show the bug?", but a repro pass must not become the stopping rule on its own. 94/213 means most LLM repro tests do not really verify the fix (p. 11–12).
   - Keep Agentless's conservative order: **nearby regression tests first, then the repro**.
5. **Regression-test choice.** Before editing, list the existing test file(s) for the module. After editing, run them.
   - Tell the model that a test asserting the *old* behavior the task changes is expected to fail. This is Agentless's LLM removal of "tests that should not be run" (p. 8).
6. **Search/Replace discipline.** Our `edit_file` already is search/replace, which Agentless validates. Keep edits small and unique; the Agentless ±10-line window suggests reading about 20–40 lines around the target before an edit.
7. **Staged pipeline through ADK `SequentialAgent`.** the official harness guide §2.3 lists `SequentialAgent`, `output_key` and `include_contents: none`, so an Agentless-like two-stage tree is declaratively expressible:
   - a localizer `LlmAgent` with read-only tools that writes `output_key: locations`;
   - then a fixer whose instruction contains `{locations}`.

   The fixer starts with a clean context, which suits 32k. **[uncertain: not yet tested in the harness; `{locations}` must always be set or ADK raises, see `docs/harness_notes.md`.]**

**Does not transfer**
- 40 patches × regression × reproduction × majority vote. A declarative ADK tree cannot run candidates and vote in 6 minutes: `ParallelAgent` branches would share /workspace, and no vote aggregator exists. The whole +19 fixes from selection (77→96) is out of reach.
- Embedding retrieval over issue-text chunks: our embeddings are node-level and queried by symbol name only.
- 4 sampled location sets: the closest we can get is asking the localizer for its top-2 alternatives.

---

## 2. AutoCodeRover (Zhang, Ruan, Fan, Roychoudhury; ISSTA'24, arXiv 2404.05427v3)

### 2.1 Summary
1. Two LLM agents (Fig. 2 p. 4):
   - a **context-retrieval agent** that calls AST-backed code-search APIs in iterative "strata" until it judges the context sufficient and outputs buggy locations;
   - a **patch agent** that writes a patch for those locations, with a format, applicability and lint retry loop.
2. The search APIs work on program structure (class, method, code snippet, optionally scoped to a class or file) and return **signatures for classes and bodies for methods**, never whole files (Table 1 p. 5, p. 5).
3. Optional **SBFL**: the top-5 suspicious methods from spectrum-based fault localization are injected as "results from an external analysis tool" before retrieval (p. 6, 9).
4. SWE-bench Lite with GPT-4 (Table 2 p. 8):
   - 19.0% pass@1, about 4 min and $0.43 per task;
   - 26.0% pass@3;
   - 22.0% with SBFL plus test validation.
5. 65.4% of plausible patches were semantically correct. Most failures were wrong content at the right place, or wrong methods within the right file (p. 9–10).

### 2.2 Results that matter

**Overall** (Table 2, p. 8)
| Benchmark | Setting | Resolved | Time | Tokens |
| --- | --- | --- | --- | --- |
| SWE-bench Lite | ACR @1 | 19.00% (57) | 195 s | 37k ($0.43) |
| SWE-bench Lite | ACR @3 | 26.00% (78) | 520 s | 112k |
| SWE-bench Lite | ACR-sbfl | 22.00% (66) | 250 s | 40k ($0.47) |
| SWE-bench Lite | SWE-agent | 18.00% (54) | – | 245k ($2.51) |
| Full SWE-bench | ACR @1 | 12.42% | – | – |
| Full SWE-bench | ACR @3 | 17.96% | – | – |
| Full SWE-bench | SWE-agent | 12.47% | – | – |

**Other results**
- **Complementarity** (Fig. 6, p. 8): ACR and SWE-agent solve 31 issues in common; ACR solves 26 uniquely and SWE-agent 23. The reason ACR loses its 23: it has "**unimplemented search APIs** (e.g., `search_file` ...)". The LLM called APIs that did not exist, got an error, and "may still fail to invoke valid search APIs in later attempts" (p. 8).
- **Token efficiency** (p. 9): 19 resolved tasks used under 10k tokens and 31 used 10k–30k. For SWE-agent, 66.7% of resolved tasks needed more than 100k.
- **Correctness** (p. 9): 51 of 78 plausible patches were correct (65.4%). All but 2 overfitting patches touched the same methods as the developer. Two further causes of overfitting:
  - the issue proposed a preliminary patch that differs from the final one;
  - the issue mentioned one case, and the developer also fixed similar cases.
- **SBFL** (p. 9): +9 resolved (57→66), and 7 of them were solved by no other run.
  - SBFL used "the developer-written test cases for each task instance (provided in SWE-bench lite)" and "the complete test-suite", so **[uncertain but likely]** it included the gold fail-to-pass tests. That is information a real agent (and we) never has.
  - The metric is not stated; Tarantula and Ochiai are only mentioned as options (p. 6).
- **Failure taxonomy** (Fig. 10, text p. 10)
  | Outcome | Share of tasks |
  | --- | --- |
  | Success | 26.0% |
  | Wrong patch, right methods | 29.3% |
  | Right file, wrong methods | 20.0% |
  | Wrong file | 18.0% |
  | No patch | 6.7% |

  So **44.7% of tasks fail at localization**. Wrong-file and no-patch cases "mention few methods / classes / files", which is exactly our tiny-PR-title regime.
- **Case study** (Fig. 9, p. 9): the example classes in the issue (`Product`, `Order`) distracted retrieval. SBFL surfaced `_prepare_related_fields_for_save`, and the agent picked the SBFL candidates that matched the issue wording (the 3rd and 5th ranked), not the top-1.

### 2.3 Method details worth copying

**Search APIs** (Table 1, p. 5), exact names
| API | Returns |
| --- | --- |
| `search_class(cls)` | signature of the class |
| `search_class_in_file(cls, f)` | signature of the class |
| `search_method(m)` | implementation of the method |
| `search_method_in_class(m, cls)` | implementation |
| `search_method_in_file(m, f)` | implementation |
| `search_code(c)` | ±3 lines around the snippet |
| `search_code_in_file(c, f)` | ±3 lines |

- Design rule (p. 5): return only the class signature, since a full class can be long. "Returning the signature to shorten context, is a better approach than cutting off the context at a certain bound." The agent then drills into methods.
- CodexGraph describes this as ACR's "core set of 7 code-specific tools" (CodexGraph p. 6).

**Stratified search** (Fig. 5, p. 6)
- Stratum 1 sees only the problem statement. The LLM extracts keyword "hints" (class and method names, file paths, code snippets; Fig. 4 p. 5) and picks **several** API calls at once, "only the necessary ones".
- The results are appended, and the LLM is asked whether the context is sufficient. If not, it starts the next stratum, whose arguments come from earlier results (for example, method names revealed by a class signature).
- Finally it outputs buggy locations as `file, class, method`.
- Limit: up to 10 retrieval rounds (p. 7).

**Patch agent** (p. 7)
- Input: the issue, the buggy locations, and the whole retrieval history (API calls, results and analysis).
- It first fetches the exact code at the buggy locations, then writes the patch.
- It retries up to 3 times if the format is wrong, the patch does not apply, or a linter flags indentation or syntax.

**SBFL integration** (p. 6)
- Method-level suspiciousness, top-5.
- Given as hints, not as locations: "the agent can then cross-reference between these two sources of information".
- With tests, the patch loop also reruns the suite up to 3 times.

**Settings** (p. 7): temperature 0.2, max_tokens 1024.

**Future work the authors suggest** (p. 11): static call-graph expansion from issue-mentioned methods, "jump-to-definition" through a language server, and forward data dependence. These are exactly the uses our `calls` graph supports.

### 2.4 Transfer to us (ranked)
1. **Implement ACR's API set as one skill script, `code_search.py`**, run with `run_skill_script` in the sandbox.
   - Parse /workspace with `ast` on demand (fast for typical repos; cache to /tmp).
   - Batched commands: `class NAME [in FILE]`, `method NAME [in CLASS|FILE]` and `code "SNIPPET" [in FILE]`. **Several queries in one call**, because ACR's multi-API strata save turns and each turn costs about 1–3k tokens of our 24k.
   - Output rules:
     - class → signature plus method signatures with line numbers;
     - method → body, truncated at about 80 lines with a hint to `read_file` the rest;
     - code → ±3 lines;
     - more than 5 matches → a list of `file:line Class.method` only.
   - **It covers async functions and modules that the provided graph lacks.**
   - Robustness (the lesson from p. 8): accept fuzzy or partial names, dotted paths such as `Response.json`, and `file.py:Class.method`. On a miss, suggest the nearest names (difflib) instead of just erroring, and never offer an API the script does not implement.
2. **Stratified search in the prompt.** Stratum 1:
   - extract every identifier, option name and error string from the task;
   - issue ONE batched search;
   - read the signatures;
   - decide whether the context is sufficient.

   Say it explicitly: "search from what the last result revealed, e.g. method names in a class signature".
3. **The sub-agent returns ACR-style buggy locations.** Our `code_analyzer` LOCATIONS format (`path:Class.function`) already mirrors this. Add "list every method the change touches", because 20.0% of ACR failures were the right file with a missed or wrong method (Fig. 10 p. 10).
4. **A cheap dynamic hint in the SBFL spirit.** SBFL itself needs failing tests we don't have. What we can do instead is run the /tmp repro script under `sys.settrace` or `coverage` and list the repo functions it executes, ranked by call count or first appearance. That is a one-test "spectrum". Combined with the issue wording, it gives the ACR-style cross-reference (Fig. 9 p. 9).
   - Most useful when the task has an example snippet but no names.
   - **[Our extrapolation; not evaluated in the paper.]** Ship it as a skill script, `trace_calls.py`.
5. **Guard against issue-proposed patches and single-case fixes** (overfitting causes, p. 9). Add to the prompt: "if the task names one case, grep for sibling cases that need the same fix".

**Does not transfer**
- SBFL with the developer test suite: hidden tests are unavailable.
- pass@3: one submission only.
- The separate patch agent with its own retry loop can only be approximated. `SequentialAgent` could do it, but `edit_file` failures already give us a retry loop inside one agent.

---

## 3. OpenHands (f.k.a. OpenDevin) (Wang et al.; ICLR 2025, arXiv 2407.16741v3)

### 3.1 Summary
1. A platform, not a method. It has an event stream of actions and observations, a Docker sandbox with bash, a Jupyter IPython server and a Playwright browser, an agent hub, multi-agent delegation, and 15 benchmarks (p. 2–6).
2. **CodeActAgent**, the default generalist, acts by emitting code: `CmdRunAction` for bash, `IPythonRunCellAction` for Python, and `BrowserInteractiveAction` (p. 3, 5).
3. **AgentSkills** are Python helpers auto-imported into IPython: `open_file`, `goto_line`, `scroll_up`/`scroll_down` (100 lines), `create_file`, `edit_file(start, end, content)`, `search_dir`, `search_file`, `find_file`, and `parse_*` for pdf, docx, image and so on (§2.3 p. 5; App. I p. 23–25).
4. SWE-bench Lite without hints, CodeActAgent v1.8 (Table 4 p. 8): **26.0% with Claude 3.5 Sonnet ($1.10)**, 22.0% with GPT-4o ($1.72), and 7.0% with GPT-4o-mini. In Table 3 p. 7, GPT-4o-mini shows 6.3%.
5. The authors' own stated limitation: "Current agent suffers a lot when editing long files" (App. A, p. 18).

### 3.2 Results that matter
**SWE-bench Lite** (Table 4 p. 8; Table 3 p. 7)
| System | Resolved |
| --- | --- |
| SWE-Agent (gpt-4-1106) | 18.0 ($1.67) |
| AutoCodeRover (gpt-4-0125) | 19.0 |
| Aider | 26.3 |
| Moatless (Claude 3.5) | 26.7 |
| Agentless (gpt-4o) | 27.3 (Table 3) |
| CodeActAgent v1.8, Claude 3.5 | 26.0 |

- The Agentless paper lists OpenDevin+CodeAct v1.8 with Claude 3.5 at 26.67% ($1.14; Agentless Table 1 p. 10).
- **The same generalist prompt** is used across software, web and misc tasks (p. 7).

**Other benchmarks**
- HumanEvalFix (Table 4 p. 8): CodeActAgent 0-shot with GPT-4o 79.3%, against SWE-agent 1-shot 87.7%. The authors attribute the gap to SWE-agent's in-context demonstration trajectory (p. 7).
- Weak models collapse: gpt-3.5 20.1% on HumanEvalFix, gpt-4o-mini 7.0% on SWE-bench Lite. **Scaffold value depends heavily on model strength.**
- Cost: one full SWE-bench Lite run with GPT-4o cost about $600 (footnote p. 19).
- CodeActSWEAgent uses an in-context demonstration adapted from a SWE-agent trajectory (App. H, p. 23).

### 3.3 Design details worth copying
- **AgentSkills inclusion rule** (p. 5): add a tool only if "(1) it is not readily achievable for LLM to write code directly (e.g., edit code and replace certain lines), and/or (2) it involves calling an external model". This is a good test for our skill scripts: a `grep` wrapper fails it, while AST search, skeletons and call tracing pass.
- **Delegation** (p. 5): `AgentDelegateAction` hands a subtask to a specialist, for example CodeAct delegating to BrowsingAgent. Delegation cost almost nothing on WebArena: 14.5 vs 15.5 (Table 5, p. 9). This matches our read-only `code_analyzer` via `agent_tool`.
- **Micro-agents** (p. 6): specialized prompts reusing a generalist's implementation, the way our skills and references work.
- **Browsing prompt** (App. K, p. 35–38): the model may emit several actions in one turn when "they are meant to be executed sequentially without any feedback". This supports the batched-search idea.
- **Integration tests with a mocked LLM** (App. E, p. 19): stored prompt→response pairs make regression tests of the agent deterministic. This would be useful for our prompt-regression checks.

### 3.4 Transfer to us (ranked)
1. **Tool-inclusion criterion for our skills** (p. 5). Only ship scripts that do something bash can't do cheaply in one line: AST search, skeletons, call tracing, and filtered repo trees.
2. **A demonstration trajectory helps.** SWE-agent's 1-shot (87.7) beat CodeAct's 0-shot (79.3) on HumanEvalFix (p. 7–8). A short worked example in our prompt (about 400 tokens: grep → skeleton → read range → edit → py_compile → test → submit) may be worth its tokens for a 31B model. **[Confounded: different agent and model; test with an A/B.]**
3. **Line-number editing is fragile on long files** (App. A p. 18). Keep `edit_file` search/replace and never switch to line-range editing.
4. The generalist CodeAct loop is our architecture already. Its SWE-bench Lite result with a strong model (26%) is *no better* than Agentless (27.3–32%) or Moatless (26.7%). The agent loop by itself is not the edge; the search primitives and the context discipline are.

**Does not transfer**
- The browser, multimodal `parse_*` tools and the IPython action space (we have fixed tools; `run_command` covers `python3 -c`).
- GPTSwarm and the event-stream internals.

---

## 4. RepoGraph (Ouyang et al.; ICLR 2025, arXiv 2410.14684v2)

### 4.1 Summary
1. A **line-level code graph** built with tree-sitter (p. 4–5):
   - Nodes are code lines of kind `def` or `ref`, carrying the name, file, line and so on.
   - Edges are `contain` (a definition contains an inner definition) and `invoke` (a definition linked to the lines that reference it).
   - References to Python built-ins and third-party imports are filtered out.
2. Retrieval: `search_repograph(term)` returns the **k-hop ego-graph** around one search term (a function or class name), flattened to text (p. 5).
3. Plug-in modes (p. 6):
   - **procedural** (RAG, Agentless): the ego-graph for the key term is appended to the localization and edit prompts;
   - **agent** (SWE-agent, AutoCodeRover): `search_repograph` becomes an extra action.
4. Gains on SWE-bench Lite are about +2 to +2.7 points absolute for every framework (Table 2 p. 7; Table 6 p. 20). **Mostly file-level localization gains** (Table 3 p. 8).
5. **1-hop, flattened, is best. 2-hop flattened (10.5k tokens) is worse than no RepoGraph** (Table 4 p. 9).

### 4.2 Results that matter

**Gains per framework** (Table 2, p. 7)
| Framework | Base | + RepoGraph | Cost |
| --- | --- | --- | --- |
| RAG, GPT-4 | 2.67 | 5.33 | +$0.04 |
| Agentless, GPT-4o | 27.33 | **29.67** (+7 issues) | $0.34→0.39; 42k→47k tokens |
| AutoCodeRover, GPT-4 | 19.00 | 21.33 | $0.45→0.58 |
| SWE-agent, GPT-4o | 18.33 | 20.33 | $2.53→2.69 |

- The headline "average relative improvement of 32.8%" (p. 2) is inflated by RAG's +99.63%. On Agentless the relative gain is 8.56% (p. 7).

**Other results**
- **With Claude 3.5 Sonnet** (Table 6, p. 20): Agentless 27.67→30.33, SWE-agent 23.00→25.33.
- **Localization coverage** (Table 3, p. 8), file / function / line:
  | Framework | Base | + RepoGraph | Gain |
  | --- | --- | --- | --- |
  | Agentless | 68.7 / 51.0 / 34.3 | 74.3 / 54.0 / 36.7 | +5.6 / +3.0 / +2.4 |
  | AutoCodeRover | 62.3 / 42.3 / 29.0 | 69.0 / 45.7 / 31.7 | +4.7 / +3.4 / +2.7 |
  | SWE-agent | 61.7 / 46.3 / 32.3 | 67.3 / 49.3 / 35.0 | – |

  The authors: file-level gains are large and line-level gains "comparatively modest".
- **Variants on Agentless** (Table 4, p. 9)
  | Metric | Full graph | 1-hop flat | 1-hop summarized | 2-hop flat | 2-hop summarized |
  | --- | --- | --- | --- | --- | --- |
  | Nodes | 1,419.3 | 11.6 | 11.6 | 54.5 | 54.5 |
  | Edges | 26,392.1 | 37.1 | 37.1 | 89.9 | 89.9 |
  | Tokens | – | 2,310.7 | 717.5 | 10,505.3 | 1,229.2 |
  | Resolve rate | – | **29.67** | 28.33 | 26.00 | 28.67 |

  2-hop flat (26.00) is below the Agentless baseline of 27.33. LLM summarization rescues 2-hop but hurts 1-hop.
- **Agent behaviour** (App. A.2, p. 16): with `search_repograph`, SWE-agent's maximum turns fall from 38 to 35 and its average from 21.47 to 19.12. The action is used mostly in the first 15 turns and is "more precise than" `search_dir`, `search_file` and `find_file`.
- **Complementarity** (Fig. 3, p. 10): RepoGraph solves 22 issues uniquely in the agent framework, against 12 in the procedural one.
- **Errors** (p. 10): contextual misalignment is the top error, then incorrect localization, then regressive fixes. Examples (App. D, p. 22–24):
  - DurationField in `forms/fields.py` edited instead of `db/models/fields`;
  - `__repr__` put on the subclass instead of the base;
  - a regression from the size of a changed return.
- **Pass vs fail** (Table 7, p. 21), Agentless+RepoGraph file / function / line localization: pass cases 91.0 / 79.8 / 65.2, failures 67.3 / 43.1 / 24.6.
- **CrossCodeEval** (Table 5, p. 9): GPT-4o EM 10.5→28.7; DeepSeek-Coder EM 10.2→19.7. **[The text on p. 9 quotes 10.8/16.7 "EM", which does not match Table 5.]**
- **Limitations** (App. E, p. 21): proprietary GPT-4-class models only, "due to the poor performance of open-source models"; Lite only; Python only.

### 4.3 Method details worth copying
- **Construction** (p. 4–5):
  1. Tree-sitter parses the `.py` files.
  2. Only the lines with definitions or calls of functions and classes are kept.
  3. Built-ins (a list from `builtins` plus `list`, `tuple` and so on) and imported third-party names, taken from each file's import statements, are removed.
- **Ego-graph** (p. 5): one search term per call, and k=1 by default. The flattened node text includes name, file, kind, category, line and methods (Fig. 2 p. 4).
- **Procedural use** (p. 6): the ego-graph of the issue keyword goes into the localization prompt, and the ego-graph of the *localized* symbol goes into the edit prompt, in a "Function/Class Dependencies" section (App. A.1, p. 16).
- **The prompt and action signatures are in Figs. 4–7, which are images and not in the extraction [uncertain].**

### 4.4 Transfer to us (ranked)
1. **Use the provided graph as RepoGraph's 1-hop ego-graph and nothing more.** After an anchor symbol is found, call `get_code_neighbors` (callers and callees, `max_neighbors` about 10) or `get_code_subgraph` with depth 1.
   - Never dump 2-hop flat text: 10.5k tokens, and below baseline (Table 4 p. 9).
   - Our `calls`-only graph roughly equals RepoGraph's `invoke` edges. RepoGraph's `contain` edges (class→method) must come from the skeleton / `code_search` script instead.
2. **Apply the graph at the edit stage, not only at search time.** Before editing function F, look at its callers, which is RepoGraph's "ego-graph of the localized symbol" in the edit prompt (p. 6).
   - This targets the top error, "contextual misalignment": right area, wrong class or level (p. 10; Fig. 15 p. 23).
   - Prompt rule: "before editing a method, check whether a base class or sibling defines the same behavior".
3. **Expect modest gains.** Around +2 points on strong models, mostly at file level (Tables 2 and 3). Since LocAgent's ablation says the same (keyword search dominates), graph tools should stay second-line and never be the first search.
4. **A `callers` fallback in the skill script.** Our graph misses async functions and module-level code. `code_search.py refs NAME` can grep `NAME(` and `.NAME(`, filtering out built-ins and third-party names the way RepoGraph's Step 2 does (p. 5). That gives an approximate reference list when the graph is empty.

**Does not transfer**
- LLM-summarized 2-hop graphs: an extra LLM call per query is only possible via a sub-agent, and it did not beat 1-hop.
- Line-level node granularity: we cannot rebuild the provided graph. A skill script could build a line-level def/ref index, but grep already approximates that.

---

## 5. CodexGraph (Liu, Lan et al.; arXiv 2408.03910v3)

### 5.1 Summary
1. The repo is indexed into a **Neo4j code graph database** with a fixed Python schema (p. 4; App. A.1 p. 15–16):
   - nodes: MODULE, CLASS, METHOD, FUNCTION, FIELD and GLOBAL_VARIABLE;
   - edges: CONTAINS, INHERITS, HAS_METHOD, HAS_FIELD and USES.
   - **There are no call edges.** The authors list "adding edges related to function calls" as future work (p. 10).
2. Indexing has two phases (p. 4–5):
   - a shallow single-pass indexer in the style of Sourcetrail;
   - a DFS/AST pass that fills in cross-file CONTAINS and INHERITS edges, resolving re-exports and relative imports.
3. **"Write then translate"** (Fig. 3 p. 5; p. 6): the primary agent writes **natural-language queries**, and a separate translation agent turns them into Cypher. The loop is iterative, stopping when the agent judges the context sufficient.
4. SWE-bench Lite, on **257/300** tasks because 43 sympy tasks ran out of memory during indexing (p. 6); Table 1, p. 7:
   - GPT-4o: 22.96%, **exactly tied with AutoCodeRover (22.96)**, against BM25 3.11;
   - DeepSeek-Coder-V2: 12.06 vs ACR 15.56;
   - **Qwen2-72B: 1.95 vs ACR 9.34.**
5. It uses the most tokens: 102k per SWE-bench task, against 76k for ACR and 15k for BM25 (Table 2, p. 8). Queries sometimes loop without producing executable Cypher (p. 8).

### 5.2 Results that matter
- **Weaker models fail with free-form graph queries** (Table 1, p. 7).
  - On SWE-bench Lite: Qwen2-72B scores 1.95% with CodexGraph but 9.34% with ACR's fixed APIs. DeepSeek-Coder-V2 scores 12.06 vs 15.56.
  - The authors: "if the underlying LLM lacks sufficient reasoning and coding capabilities, the LLM agent ... may struggle to formulate appropriate graph queries" (p. 9).
  - **This is the most relevant number for a 31B INT4 model.**
- **Removing the translation agent** (Table 3, p. 9; CrossCodeEval): GPT-4o EM falls 27.90→8.30, and Qwen2 EM 5.00→0.50. Asking one agent to reason *and* write formal queries is very costly.
- **One query per round vs several** (Fig. 4, p. 8):
  - on SWE-bench Lite, a single query per round gives 22.96 and multiple queries 17.90;
  - on CrossCodeEval, multiple queries are better (27.90 vs 25.90 EM).
  - **[The text on p. 8 says "26.43 vs 27.90" for CrossCodeEval while the figure reads 25.90; minor inconsistency.]**
  - For reasoning-heavy issue resolution, precise narrow queries beat many broad ones.
- **Everything else**: on CrossCodeEval and EvoCodeBench, CodexGraph with GPT-4o is best, but BM25 is strong for completion (Table 1, p. 7). ACR "is designed with code tools tailored for SWE-bench tasks" (p. 8).

### 5.3 Method details worth copying
- **Schema attributes** (App. A.1, p. 15): METHOD has name, file_path, class, code and signature, and code is stored as an index to the fragment (p. 4). This is a good design for any symbol index we build in a skill script.
- **Structure-aware queries worth supporting** (p. 5): "Find classes under a certain module that contain a specific method" and "Retrieve the module where a certain class is defined, along with the functions it contains".
- The split between an analysis agent and a query-translation agent is in effect what our `agent_tool` sub-agent already does. Ask it in natural language; it handles the tool syntax.

### 5.4 Transfer to us (ranked)
1. **Do not give Gemma a query language.** Fixed, typed search commands (ACR style) beat an open query language for models below GPT-4o: Qwen2-72B scores 9.34 vs 1.95 (Table 1 p. 7).
   - `code_search.py` should expose a few verbs with simple positional arguments, never Cypher, SQL or complex regex.
2. **Natural-language questions to the sub-agent.** The CodexGraph ablation (Table 3 p. 9) supports keeping the main agent's requests to `code_analyzer` in natural language and letting the sub-agent pick tools and arguments.
3. **One precise query per round for issue resolution** (Fig. 4, p. 8). This pulls against ACR's "several APIs per stratum", but the two are compatible: batch *distinct identifiers from the task*, but don't fan out speculative queries. Put it in the prompt as "batch the exact names you have; don't spray guesses".
4. **Add the missing structure edges in our own index.** Our provided graph has only calls. INHERITS, HAS_METHOD and CONTAINS (module→class/function) are exactly what CodexGraph and the RepoGraph error analysis say matter for "put it in the base class, not the subclass".
   - `code_search.py class NAME` should print bases and subclasses: grep for `class X(NAME` and for `NAME(` in class definitions.

**Does not transfer**
- Neo4j, Cypher and a translation LLM: no DB in the sandbox is likely, and each translation would be an extra model call.
- Indexing cost: CodexGraph hit OOM on big repos (sympy, p. 6). Our script must be lazy and per-file, with no whole-repo graph build under the 6-minute limit.

---

## 6. Cross-paper: What localization method should a declarative 31B agent use?

### Evidence summary
| Finding | Source |
| --- | --- |
| Localization is the main failure point: 44.7% of ACR tasks fail at file or method localization, and Agentless correct-location rates track solve rates | ACR Fig. 10 p. 10; Agentless p. 11 |
| Name-based search is the core. ACR's 7 structural APIs match CodexGraph's flexible queries with GPT-4o, and beat them with weaker models (9.34 vs 1.95 with Qwen2-72B) | ACR Table 1 p. 5; CodexGraph Table 1 p. 7 |
| LocAgent (read earlier): removing SearchEntity costs −19 file-accuracy points; removing graph traversal costs −2 | `research/04_locagent_paper.md` |
| Compressed views beat raw text. Skeleton 58.33% vs full file 53.67% at about 1/7 the cost. Class signature instead of class body. 1-hop graph (2.3k tokens) beats 2-hop (10.5k) | Agentless Table 2 p. 12; ACR p. 5; RepoGraph Table 4 p. 9 |
| Hierarchy helps: file → element → lines beats file → lines | Agentless Table 2, p. 13 |
| Graphs add about +2 points, mostly at file level, and only on strong models | RepoGraph Tables 2, 3, 6 |
| Agentic search matters most when the issue has no location clue (our 59%) | Agentless Fig. 9c, p. 17–18 |
| Tool robustness matters: ACR lost many of its 23 SWE-agent-only tasks to calls of a non-existent `search_file` | ACR p. 8 |
| Batching saves turns: ACR strata, and OpenHands' multi-action browsing turns | ACR Fig. 5 p. 6; OpenHands App. K |
| But broad speculative multi-querying hurts on issue resolution | CodexGraph Fig. 4 p. 8 |

### Recommendation (in priority order)
1. **Lexical anchors first**, as the prompt already says. Grep every identifier, string and option in the task. Then make **one batched `code_search.py` call** (ACR APIs: class → signature, method → body, code → ±3 lines) over all extracted names.
2. **Skeleton before reading.** For each of the top 1–3 candidate files, run `skeleton.py`, pick the functions, then `read_file` only those ranges. This is the Agentless hierarchy under our 150-line and 24k-token limits.
3. **When there are no anchors** (about 59% of tasks):
   - Get `repo_tree.py`, a filtered package tree with top-level symbols per file, capped at about 2k tokens.
   - Have the model name its top-3 files from the title's domain words.
   - Cross-check with `search_similar_code` on the best guessed symbol and with grep for domain words.
   - If the task has a runnable example, run it under `trace_calls.py` to get the repo functions it executes (our SBFL substitute).
   - Delegate this whole step to `code_analyzer` with a natural-language question. It returns ACR-style `path:Class.method` locations, which keeps our main context clean (CodexGraph's write/translate split, OpenHands delegation).
4. **Graph as a 1-hop check at edit time**: callers, callees and siblings of the chosen function via `get_code_neighbors`, plus base and subclasses via `code_search.py`. Never use 2-hop dumps, and never use the graph as the first search.
5. **Verify** with nearby regression tests first, then the 3-state repro script. Do not treat a repro pass as proof, since 94/213 repro tests were correct.
6. **Optional, to test:** a `SequentialAgent` split into a localizer (read-only, `output_key: locations`) and a fixer (`{locations}` in its instruction). This gives Agentless's staged control plus a fresh 32k context for editing. A/B it against the current single agent with `code_analyzer`.

### What NOT to build
- Multi-sample patch voting: this is Agentless's largest gain (77→96), but it cannot be expressed or afforded in 6 minutes without shared-workspace conflicts.
- Cypher or any query language for the model.
- LLM-summarized graphs.
- Embedding RAG over issue text.
- SBFL with real test suites.

### Most actionable deliverables
- **Skill scripts:**
  - `code_search.py`: ACR APIs, batched and fuzzy, with class bases/subclasses and a `refs` fallback;
  - `skeleton.py`;
  - `repo_tree.py`;
  - `trace_calls.py`.
- **Prompt edits:**
  - hierarchical localization;
  - batch the exact names only;
  - a 1-hop graph check before editing;
  - check the base class vs the subclass and sibling cases;
  - the 3-state repro template;
  - a regression-test-first verification order.
