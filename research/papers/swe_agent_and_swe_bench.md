# SWE-agent and SWE-bench: full-text notes

Sources, both read in full including appendices, from the plain-text PDF extractions:
- **[SA]** Yang, Jimenez et al., *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*, NeurIPS 2024 (arXiv 2405.15793v3), 118 pages.
- **[SB]** Jimenez, Yang et al., *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?*, ICLR 2024 (arXiv 2310.06770v3), 52 pages.

**Page convention.** "p. N" counts pages from 1, with a new page after each `=== PAGE ===` separator. In both files this matches the printed page number.

**Marks.**
- **[uncertain]** means a figure's labels or values were garbled in the text extraction, or the paper contradicts itself.
- **[inference]** means our own reasoning, not a claim from the paper.

---

## Part 1: SWE-agent [SA]

### 1.1 Summary
1. The paper argues that LM agents are a new kind of user and need an **agent-computer interface (ACI)**: a small set of LM-friendly commands plus concise feedback. The raw Linux shell is a poor fit.
2. The ACI adds a windowed file viewer (100 lines), summarized search capped at 50 results, a line-range `edit` guarded by a linter, and context management: the last 5 observations stay in full and older ones collapse to one line.
3. With GPT-4 Turbo it resolves 12.47% of SWE-bench full and 18.00% of Lite. The best earlier result was 3.8% (non-interactive RAG). Shell-only with the same model gets 11.00% on Lite.
4. Ablations on Lite show that every ACI piece matters: no edit tool costs −7.7, iterative search −6.0, a full-file viewer −5.3, no linter −3.0, full history −3.0, no demo −1.7.
5. Agents succeed fast and fail slowly (resolved runs: median 12 steps). 52% of failures are wrong or over-specific implementations, and 23.4% are edit loops that never recover.

### 1.2 Quantitative results

**Main results (Table 1, p. 6).** % resolved, with $ average cost per resolved instance.

| System | Full | Lite |
|---|---|---|
| RAG, GPT-4 Turbo | 1.31 ($0.13) | 2.67 ($0.13) |
| RAG, Claude 3 Opus | 3.79 ($0.25) | 4.33 ($0.25) |
| Shell-only, GPT-4 Turbo | – | 11.00 ($1.46) |
| Shell-only, GPT-4 Turbo, no demo | – | 7.33 ($0.79) |
| **SWE-agent, GPT-4 Turbo** | **12.47** (286/2,294) ($1.59) | **18.00** (54/300) ($1.67) |
| SWE-agent, Claude 3 Opus | 10.46 ($2.59) | 13.00 ($2.18) |

- SWE-agent costs 8–13× more than RAG and resolves 6.7× as many tasks. It is a 64% relative gain over Shell-only (p. 5).
- The per-instance budget was $4. When a run hits it, the edits so far are auto-submitted (p. 5).

**Other benchmarks and models**
- HumanEvalFix pass@1 (Table 2, p. 6): Python 87.7, JS 89.7, Java 87.9. The best prior system scored 57.9 on Python. **[uncertain]** The text on p. 5 says "88.3%"; the abstract and table say 87.7.
- Open models: Llama 3 and DeepSeek Coder were tried and found "subpar" in the agent setting. Llama 3's 8k context is called too small; GPT-4 Turbo and Opus have 128k and 200k (p. 5).

**ACI ablations (Table 3, p. 6; SWE-bench Lite, GPT-4 Turbo; default = 18.0)**

| Component | Variant | % resolved | Δ |
|---|---|---|---|
| Editor | `edit` **with linting** (default) | 18.0 | – |
| | `edit` without linting | 15.0 | −3.0 |
| | No edit tool (shell redirection, `sed`) | 10.3 | −7.7 |
| Search | **Summarized** (default) | 18.0 | – |
| | Iterative (`next`/`prev`, one hit at a time) | 12.0 | −6.0 |
| | No search tool (shell only) | 15.7 | −2.3 |
| File viewer | 30 lines | 14.3 | −3.7 |
| | **100 lines** (default) | 18.0 | – |
| | Full file | 12.7 | −5.3 |
| Context | **Last 5 observations** (default) | 18.0 | – |
| | Full history | 15.0 | −3.0 |
| | Without demonstration | 16.3 | −1.7 |

- Iterative search does *worse than no search tool*. Agents step through every match with `next` and burn their budget (p. 6).

**Hyperparameter sweep (Table 5, p. 25).** 37 dev instances, mean of 5 samples.

| Model | Temp | Window | History | % resolved |
|---|---|---|---|---|
| GPT-4T | 0.0 | 100 | Full | 14.1 |
| GPT-4T | 0.0 | 100 | Last 5 | **15.1** |
| GPT-4T | 0.0 | 200 | Full | 9.2 |
| GPT-4T | 0.0 | 200 | Last 5 | 10.8 |
| GPT-4T | 0.2 | 100 | Full | 10.8 |
| GPT-4T | 0.2 | 100 | Last 5 | 12.4 |
| GPT-4T | 0.2 | 200 | Full | 8.7 |
| GPT-4T | 0.2 | 200 | Last 5 | 10.8 |
| Opus | 0.0 | 100 | Full | 5.4 |
| Opus | 0.0 | 100 | Last 5 | 8.1 |
| Opus | 0.0 | 200 | Full | 7.0 |
| Opus | 0.0 | 200 | Last 5 | 7.1 |
| Opus | 0.2 | 100 | Full | 7.4 |
| Opus | 0.2 | 100 | Last 5 | 8.1 |
| Opus | 0.2 | 200 | Full | 8.1 |
| Opus | 0.2 | 200 | Last 5 | 6.8 |

- Final configuration: temperature 0.0, window 100, last-5 history.
- For Opus, three configurations tie (p. 25).
- A 200-line window is worse than 100 lines in 7 of 8 pairs.

**Variance and pass@k (Table 10, p. 35).** Six Lite runs scored 17.33, 18.00, 18.00, 18.67, 17.33, and 18.33 (average 17.94 ± 0.49).

| k | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| pass@k | 17.94 | 23.89 | 27.35 | 29.67 | 31.33 | 32.67 |

Average variance is low, but which instances get solved changes a lot between runs.

**By repository (Table 6, p. 26).** SWE-agent with GPT-4 on Lite:

| Repo | Share of Lite | % resolved |
|---|---|---|
| django | 114 | 26.32 |
| sympy | 77 | 10.39 |
| requests | 6 | 33.33 |
| pytest | 17 | 17.65 |
| sklearn | 23 | 17.39 |
| matplotlib | 23 | 13.04 |
| sphinx | 16 | 6.25 |
| flask | 3 | 0 |
| xarray | 5 | 0 |

**By year (Table 7, p. 26).** GPT-4 by issue year: 2023 23.33, 2022 21.05, 2021 23.81, 2020 10.61, before 2020 17.14. There is no correlation with age, so the paper argues contamination is not driving results (p. 5, p. 26).

**Localization (B.9, p. 37).** File-level F1 between edited files and gold files is 59.05% for SWE-agent with GPT-4 and 45.47% for BM25 with Claude 3 Opus.

**Patch statistics (Table 11, p. 36).** Median / mean, computed on values below the 90th percentile.

| | Lines + | Lines − | Hunks | Files |
|---|---|---|---|---|
| SWE-agent GPT-4, resolved | 3.0 / 5.7 | 1.0 / 1.32 | 1.0 / 1.52 | 1.0 / 1.22 |
| SWE-agent GPT-4, any | 12.0 / 16.58 | 1.0 / 1.35 | 2.0 / 1.83 | 1.0 / 1.53 |
| Gold, resolved | 2.0 / 3.58 | 1.0 / 1.98 | 1.0 / 1.3 | 1.0 / 1.0 |
| Gold, any | 7.0 / 11.67 | 2.0 / 4.05 | 2.0 / 2.45 | 1.0 / 1.24 |

Agent patches come out larger than gold patches, mostly because leftover reproduction code ends up in the diff (p. 36). Resolved tasks tend to be the small, single-file ones.

**Endings (Table 13, p. 38)**

| Run | Submit | Exit-cost, with edits | Exit-cost, no edits | Early exit |
|---|---|---|---|---|
| GPT-4, full, resolved | 266 | 20 | 0 | 0 |
| GPT-4, full, all | 1,589 | 630 | 48 | 1 |
| Opus, full, all | 882 | 1,048 | 73 | 1 |

- Instances that end with an agent `submit` resolve at 14.3%. Instances cut off by the cost limit resolve at 3.1% (p. 38).
- Malformed output ended only 2 runs in total (p. 38).

### 1.3 The ACI in full

**Design principles (p. 3)**
1. Actions should be simple, with few options and short docs.
2. Actions should be compact and efficient: one action per higher-level operation.
3. Feedback should be informative but concise.
4. Guardrails stop errors from spreading and speed recovery.

The agent runs a ReAct loop: one thought and one command per turn. Plain bash commands stay available (p. 3).

**Commands (Table 4, p. 17)**

| Command | Format | Documentation shown to the LM |
|---|---|---|
| `open` | `open <path> [<line_number>]` | "Opens the file at the given path in the editor. If line_number is provided, the window will move to include that line." |
| `goto` | `goto <line_number>` | "Moves the window to show line_number." |
| `scroll_down` | `scroll_down` | "Moves the window up 100 lines." **[uncertain]** As printed, this and the next docstring are swapped; they are probably a typo. |
| `scroll_up` | `scroll_up` | "Moves the window down 100 lines." |
| `search_file` | `search_file <search_term> [<file>]` | "Searches for search_term in file. If file is not provided, searches in the current open file." |
| `search_dir` | `search_dir <search_term> [<dir>]` | "Searches for search_term in all files in dir. If dir is not provided, searches in the current directory." |
| `find_file` | `find_file <file_name> [<dir>]` | "Finds all files with the given name in dir. If dir is not provided, searches in the current directory." |
| `edit` | `edit <n>:<m>` ⏎ `<replacement_text>` ⏎ `end_of_edit` | "Replaces lines n through m (inclusive) with the given text in the open file. All of the replacement_text will be entered, so make sure your indentation is formatted properly. Python files will be checked for syntax errors after the edit. If an error is found, the edit will not be executed. Reading the error message and modifying your command is recommended as issuing the same command will return the same error." |
| `create` | `create <filename>` | "Creates and opens a new file with the given name." |
| `submit` | `submit` | "Generates and submits the patch from all previous edits and closes the shell." |

**File viewer (p. 4, p. 16–18, Fig. 10 on p. 18)**
- It shows at most **100 lines**. The header reads `[File: /path (N lines total)]`, then `(K more lines above)`, the numbered lines as `NNN:code`, and `(M more lines below)`.
- Commands are designed to build on the viewer's output, so the model never computes line offsets. The paper's example: with `sed`, paging to the next 100 lines means recomputing start and end lines (p. 18).

**Search output format (Fig. 10, p. 18; examples on p. 60, p. 74)**
- `find_file`: `Found 2 matches for "atmosphere.py" in /repo/pvlib:` followed by one full path per line.
- `search_dir`: `Found 4 matches for "X" in /repo:` followed by lines like `/repo/pvlib/atmosphere.py (2 matches)`, then `End of matches for "X" in /repo`. It lists **files with match counts only, not the matching lines**.
- `search_file`: `Found 2 matches for "X" in /repo/f.py:` followed by `Line 12:<line text>`, then `End of matches ...`.
- Guardrail: **at most 50 results**. Past that, nothing is printed except a request to narrow the query, e.g. `More than 182 files matched for "Derivative" in /sympy__sympy. Please narrow your search.` (p. 3–4, p. 20, p. 74). The cost is that the agent must spend another call on a new query (p. 20).

**Linter-guarded edit (p. 4, p. 18–20)**
1. The edit is applied, then this runs on the open file:
   `flake8 --isolated --select=F821,F822,F831,E111,E112,E113,E999,E902 "$CURRENT_FILE" 2>&1` (p. 19)
   - F821/F822: undefined names
   - F831: duplicate argument
   - E111–E113: indentation
   - E999: syntax error
   - E902: file unreadable
2. If there is no output, the edit stays. The viewer re-renders **centered on the edited lines**, followed by: "File updated. Please review the changes and make sure they are correct (correct indentation, no duplicate lines, etc). Edit the file again if necessary." (seen in the trajectories, e.g. p. 53).
3. If there is output, the edit is **reverted** and this message appears instead (Fig. 11, p. 19–20):
   - "Your proposed edit has introduced new syntax error(s). Please understand the fixes and retry your edit commmand."
   - `ERRORS:` followed by lines like `- F821 undefined name '...'`
   - "This is how your edit would have looked if applied", then the viewer snippet
   - "This is the original code before your edit", then the viewer snippet
   - "Your changes have NOT been applied. Please fix your edit command and try again. You either need to 1) Specify the correct start/end line arguments or 2) Correct your edit code. DO NOT re-run the same failed edit command. Running it again will lead to the same error."
4. The authors tested variants of this message and found **all three parts help** (p. 19):
   - Without the error type, the model misdiagnoses.
   - Without the after-snippet, it re-issues the same command more often.
   - Without the original snippet, it edits against stale content from earlier turns.
5. Drawback: the guard forces an order on some multi-step edits, e.g. removing a parameter before its uses (p. 20).

**Empty output (p. 4, p. 43).** When a command prints nothing, the agent sees "Your command ran successfully and did not produce any output". A bare prompt confused agents, and they ran extra commands to check what had happened.

**Next-step template (Fig. 30, p. 43)**
```
{OBSERVATION}
(Open file: /path/to/open/file.py)
(Current directory: /path/to/cwd)
bash-$
```

**History processor (p. 4, p. 43)**
- Every observation before the last 5 is replaced with `Old output omitted (N lines)` (Fig. 31).
- The thoughts and actions themselves are kept.
- Two reasons are given: fewer tokens, and no outdated file contents in context.
- Ablation: 18.0 vs 15.0 with full history (Table 3).

**Format errors (p. 4, p. 43–44)**
- A malformed response gets this reply (Fig. 32): "Your output was not formatted correctly. You must always include one discussion and one command as part of your response. Make sure you do not have multiple discussion/command tags. Please make sure your output precisely matches the following format: …"
- Once the agent answers validly, the malformed turn is removed from history. Every error message except the first is also dropped (p. 4).
- The episode ends after 3 malformed responses in a row (p. 43). **[uncertain]** Fig. 26 on p. 39 says "2+ consecutive format errors".
- The paper calls this cleanup "momentum": the history stays full of correct examples.
- Three response formats were tried: markdown code block, JSON, and XML (p. 43).

**Configuration (A.3, p. 21–23).** One YAML file defines:
- the templates: system, instance, next_step, next_step_no_output, format_error, and demonstration
- demonstration trajectories
- environment variables (CURRENT_FILE, CURRENT_LINE, WINDOW_SIZE, …)
- command files, i.e. bash or Python functions with a YAML docstring header
- `parse_function` and `history_processor`

The paper notes that "a demonstration that uses more complicated commands … may increase the frequency with which the agent uses the command" (p. 23).

### 1.4 Prompts, verbatim

**System prompt (Fig. 27, p. 39–40)**
> SETTING: You are an autonomous programmer, and you're working directly in the command line with a special interface.
> The special interface consists of a file editor that shows you 100 lines of a file at a time. In addition to typical bash commands, you can also use the following commands to help you navigate and edit files.
> COMMANDS: {documentation}
> Please note that THE EDIT COMMAND REQUIRES PROPER INDENTATION. If you'd like to add the line '        print(x)' you must fully write that out, with all those spaces before the code! Indentation is important and code that is not indented correctly will fail and require fixing before it can be run.
> RESPONSE FORMAT: Your shell prompt is formatted as follows: (Open file: <path>) <cwd> $
> You need to format your output using two fields; discussion and command. Your output should always include one discussion and one command field EXACTLY as in the following example: [DISCUSSION … ```ls -a```]
> You should only include a SINGLE command in the command section and then wait for a response from the shell before continuing with more discussion and commands. Everything you include in the DISCUSSION section will be saved for future reference. If you'd like to issue two commands at once, PLEASE DO NOT DO THAT! … You're free to use any other bash commands you want (e.g. find, grep, cat, ls, cd) in addition to the special commands listed above. However, the environment does NOT support interactive session commands (e.g. python, vim), so please do not invoke them.

**Demonstration wrapper (Fig. 28, p. 40–41)**
> Here is a demonstration of how to correctly accomplish this task. It is included to show you how to correctly use the interface. You do not need to follow exactly what is done in the demonstration. --- DEMONSTRATION --- … --- END OF DEMONSTRATION ---

- The example demo is a marshmallow rounding fix. It ends with: rerun `reproduce.py` → `rm reproduce.py` → "rm doesn't have any output when it deletes successfully, so that must have worked" → `submit`.
- The authors "are unsure if demonstrations actually help agents understand the nuances of domain specific problem solving". They think it "primarily … help[s] the agent learn to issue properly formatted commands" (p. 41).
- Setting `put_demos_in_history` places the demo as separate turns rather than one message. Which works better depends on the model (p. 40).

**Instance template (Fig. 29, p. 41–42)**
> We're currently solving the following issue within our repository. Here's the issue text: ISSUE: {issue}
> INSTRUCTIONS: Now, you're going to solve this issue on your own. Your terminal session has started and you're in the repository's root directory. You can use any bash commands or the special interface to help you. Edit all the files you need to and run any checks or tests that you want. Remember, YOU CAN ONLY ENTER ONE COMMAND AT A TIME. You should always wait for feedback after every command. When you're satisfied with all of the changes you've made, you can submit your changes to the code base by simply running the submit command. Note however that you cannot use any interactive session commands (e.g. python, vim) in this environment, but you can write scripts and run them. E.g. you can write a python script and then run it with `python <script_name>.py`.
> NOTE ABOUT THE EDIT COMMAND: Indentation really matters! When editing a file, make sure to insert appropriate indentation before each line!
> IMPORTANT TIPS:
> 1. Always start by trying to replicate the bug that the issues discusses. If the issue includes code for reproducing the bug, we recommend that you re-implement that in your environment, and run it to make sure you can reproduce the bug. Then start trying to fix it. When you think you've fixed the bug, re-run the bug reproduction script to make sure that the bug has indeed been fixed.
> 2. If you run a command and it doesn't work, try running a different command. A command that did not work once will not work the second time unless you modify it!
> 3. If you open a file and need to get to an area around a specific line that is not in the first 100 lines, say line 583, don't just use the scroll_down command multiple times. Instead, use the goto 583 command. It's much quicker.
> 4. If the bug reproduction script requires inputting/reading a specific file, such as buggy-input.png, and you'd like to understand how to input that file, conduct a search in the existing repo code, to see whether someone else has already done that. Do this by running the command: find_file "buggy-input.png" If that doesn't work, use the linux 'find' command.
> 5. Always make sure to look at the currently open file and the current working directory (which appears right after the currently open file). The currently open file might be in a different directory than the working directory! Note that some commands, such as 'create', open files, so they might change the current open file.
> 6. When editing files, it is easy to accidentally specify a wrong line number or to write code with incorrect indentation. Always check the code after you issue an edit to make sure that it reflects what you wanted to accomplish. If it didn't, issue another command to fix it.

On how the tips were made: they "were developed manually and iteratively" from failed dev-set trajectories, and "representing feedback for common mistakes as tips is surprisingly effective" (p. 41). Across templates, "providing tips which tell agents to not make specific mistakes, avoid common pitfalls, and use helpful execution signals are effective" (p. 39).

### 1.5 Trajectory behaviour and statistics

**Turns to resolution (B.3.1, p. 26)**
- GPT-4 on full: mean 14.71 turns, median 12, 75th percentile 18.
- Opus on Lite: mean 12.71, median 13, 75th percentile 15.

**Agents succeed quickly and fail slowly (p. 8, Fig. 15 on p. 27)**
- Resolved runs: median $1.21 and 12 steps.
- Unresolved runs: mean $2.52 and 21 steps. **[uncertain]** The paper compares a median with a mean here.
- 93.0% of resolved instances were submitted before the budget ran out, against 69.0% of all instances. The authors "suspect that increasing the maximum budget or token limit are unlikely to substantially increase performance."
- If the first approach, usually visible in turns 10–20, fails, agents rarely recover. They keep "continued local editing rather than additional exploration" (p. 27, p. 30).
- Submits cluster at turns 10–20, with a peak around turn 10 (p. 30). The $4 limit works out to roughly 30–40 turns (p. 30).

**Phases (p. 7–8, Table 8 on p. 28, Fig. 7 on p. 8)**
1. Every trajectory starts with either `create` (reproduction) or `find_file`/`search_dir` (localization). From the transition heatmap: START→create 0.65, START→search_dir 0.19, START→find_file 0.16 (Fig. 21, p. 33).
2. The most common pattern is `create, edit, python` in turns 1–3 (156 times).
3. Localization starts broad and narrows: `search_dir → open → search_file → goto`. After `open`, the next action is search_file 0.35, edit 0.25, scroll_down 0.18, goto 0.09 (p. 32).
4. From turn 5 on, `edit` and `python` alternate: edit, run the repro script, edit again. `edit` is the most frequent command in turns 5–31 (p. 30).
5. A typical ending is `edit, python, rm, submit` (p. 32).
6. Failure loops are visible in the data: `edit` ×4 is followed by another edit 0.85 of the time, and `scroll_down` ×4 by another scroll_down 0.72 (Fig. 24, p. 34).

**Editing is hard (p. 8, p. 31–32)**
- 1,185 of 2,294 runs (51.7%) have at least one failed (linted-out) edit: median 3 per run, max 33.
- Among the 286 resolved runs, 113 (31.5% as printed) have one or more failed edits, with a median of 2 and a max of 26. **[uncertain]** 113/286 is 39.5%, not 31.5%.
- Within resolved runs, there were 135 streaks of failed edits and 104 of them recovered. Recoveries took 2.03 attempts on average; non-recoveries took 4.22.
- Across all runs: 810 recoveries vs 555 non-recoveries, at 2.2 vs 5.59 attempts.
- **P(an edit attempt eventually succeeds) is 90.5% with no prior failure and 57.2% after one failure**, so there is a 42.8% chance of never recovering (Fig. 20, p. 31–32).

**Failure modes (Fig. 8 on p. 8, B.4 on p. 32–35, Table 9 on p. 35)**
- Method: GPT-4o labeled the 248 unresolved Lite runs using the trajectory, the model's patch, and the gold patch. It agreed with the authors on 87% of a hand-labeled validation set of 15.

| Category (definition from Table 9, p. 35) | % of unresolved |
|---|---|
| Incorrect implementation: changed a reasonable area, but the change doesn't fix the issue | **39.9** |
| Failed edit recovery: loop of failing edits | **23.4** |
| Failed to find edit location: opened the right file but didn't edit the right spot | 12.9 |
| Overly specific implementation: fixes only the literal case and may change other behaviour | **12.1** |
| Gave up prematurely | 4.8 [uncertain] |
| Failed to find relevant file: never opened the correct file | 2.4 [uncertain] |
| Can't reproduce | 2.4 [uncertain] |
| Ran out of budget: on track but the episode ended | 2.0 [uncertain] |

- Incorrect plus overly specific implementation make up **52.0%** (stated on p. 8 and p. 35), and 23.4% is stated too. Those three values are certain.
- The last four rows are assigned by label order in the garbled Figure 8; that order may not be reliable.
- Localization failures total about 15% (12.9 + 2.4). Most failures happen *after* the agent is already in the right place.

**Qualitative cases (App. D, p. 45–116)**
- `requests-2317` (resolved, p. 45–56): correct, but the agent wrote bytes-decoding logic by hand. The existing `to_native_string` utility, already imported in the file, does the same job.
- `pylint-5859` (resolved, p. 57–71):
  - `search_dir "--notes"` failed twice with the same grep "unrecognized option" error because the term began with `--`. The agent repeated the identical command before switching to `notes`.
  - The final regex `(?=\W|$)` passes the tests but differs from the gold `(?=(:|\s|\Z))`, which could have side effects the tests don't catch.
- `sympy-21614` (failed, p. 72–92): the agent found `class Derivative` at line 1053 of a 3,389-line file, then called `scroll_down` about 20 times until the cost limit. The fix was a 3-line `kind` property at line 1707. `search_file "kind"` would have found the location.
- `django-14411` (failed, p. 92–116):
  - The agent edited the wrong abstraction (a Field `label_tag` override). The gold fix is `Widget.id_for_label` returning None.
  - It hit an F821 lint error (missing `format_html` import) and recovered, but put the import mid-file.
  - It **submitted without testing**, reasoning that it could not run Django.

---

## Part 2: SWE-bench [SB]

### 2.1 Summary
1. SWE-bench has 2,294 tasks from real GitHub issues and the merged PRs that fixed them, across 12 popular Python repositories. The model gets the issue text and the repository at the PR's base commit, and must produce a patch.
2. A patch is graded by running tests: the PR's **FAIL_TO_PASS** tests must now pass, and its **PASS_TO_PASS** tests must still pass.
3. Baselines are non-interactive: BM25 or "oracle" file retrieval, then generate a whole patch in one shot. With BM25, the best model resolves 1.96% (Claude 2 in the original run, 1.97 in the later table; Claude 3 Opus later reached 3.79).
4. Harder tasks mean more context. More retrieved context *lowers* resolve rates even though it improves recall. Collapsing files to the edited lines ±15 raises them.
5. Model patches are shorter and simpler than gold ones. Models write plain Python instead of reusing codebase utilities, and most failed patches that do apply pass no FAIL_TO_PASS test at all ("No-Op").

### 2.2 How tasks are built (§2.1 on p. 2, A.1–A.4 on p. 16–21)
1. **Scrape.** Pull all PRs from 12 popular repositories (top PyPI packages), about 90k in total (93,139 per Table 10, p. 20).
2. **Attribute filter.** Keep PRs that are merged, resolve a linked issue ("fixes #N", etc.), and change test files (path contains "test"/"testing"). That leaves 11,407 (Table 10).
3. **Execution filter.** Per repository version, in a conda environment:
   - check out the base commit and install
   - apply the test patch and run the tests (log_pre)
   - apply the gold patch and run again (log_post)
   - drop the task on any failure. This step "generally removes half of the candidate task instances" (p. 19).
4. **Validation rules.**
   - Keep only tasks with at least one fail→pass test.
   - Drop tasks whose log_pre contains `ImportError` or `AttributeError`.
   - Drop tasks whose tests call functions or classes first introduced by the gold patch, "since naming such constructs is typically an arbitrary process … resolving tests such as these may be an impossible task even for human developers" (p. 16, p. 19).
   - Result: **2,294** tasks (Table 10, p. 20). Django alone contributes 850 and sympy 386 (Fig. 3, p. 4).
5. **Problem statement.** The issue titles and bodies, plus issue comments made before the PR's first commit (to avoid leakage). PR comments go into `hints_text`, which the paper's experiments do not use (p. 17–18).
6. **Test/solution split.** Diff blocks whose file path contains test keywords form the test patch T. The rest form the gold patch δ (p. 18).
7. **Grading (A.4, p. 20–21).**
   - Reset, install, apply T, then apply the prediction. If it fails to apply, the harness tries to repair it (drop context lines, recompute headers). If that also fails, the score is 0.
   - Then run the test files named in T.
   - **Resolved means every FAIL_TO_PASS test and every PASS_TO_PASS test passes**, and a missing test counts as failed.
   - FAIL_TO_FAIL and PASS_TO_FAIL tests are ignored (p. 21).
8. **Lite** is 300 tasks chosen to be more self-contained functional bug fixes (p. 3–4). **[uncertain]** Appendix A.7 (p. 25) is truncated in the extraction.
9. **Train set.** 19,000 issue-PR pairs from 37 other repositories, with no test requirement (p. 2, p. 4).

### 2.3 What makes tasks hard (Table 1 on p. 4, Table 11 on p. 23, p. 21–23)

| Attribute | Mean | Max |
|---|---|---|
| Issue length (words) | 195.1 | 4,477 |
| Codebase files (non-test) | 3,010 | 5,890 |
| Codebase lines (non-test) | 438K | 886K |
| Gold lines edited | **32.8** | 5,888 |
| Gold files edited | **1.7** | 31 |
| Gold functions edited | **3** | 36 |
| Fail-to-pass tests | 9.1 | 1,633 |
| Total tests | 120.8 | 9,459 |

- **Medians** (p. 21, p. 23): a 140-word issue, a codebase just under 1,900 files and 400K lines, a gold patch that edits **a single function, about 15 lines**, **1 F2P test** and **51 P2P tests**.
- 40% of tasks have two or more F2P tests (p. 3).
- Per-repository mean lines edited ranges from 18.5 (django) to 124.8 (xarray). Mean files edited ranges from 1.4 (pytest) to 2.45 (xarray) (Table 11, p. 23).
- Issue tags (Table 13, p. 24): Bug 442, Feature 167, Regression 39, Other 1,641. **The benchmark is not only bug fixes.**
- Images: 32% of matplotlib issues and 10% of seaborn issues embed images, against 2% overall (p. 6).
- Resolved tasks are the smaller ones. Model patches that apply are **less than half the length** of gold patches ("74.5 versus 30.1 lines" in the text, p. 7; **[uncertain]** 30.1 is ChatGPT-3.5's row in Table 8, and Claude 2 is 19.6) and "rarely edit more than a single file" (p. 7).

### 2.4 Retrieval, context length, and results

**BM25 resolve rate by context budget (Table 2, p. 5)**

| Model | 13k | 27k | 50k |
|---|---|---|---|
| Claude 2 | **1.96** | 1.87 | 1.22 |
| SWE-Llama 7b | **0.70** | 0.31 | 0.00 |
| SWE-Llama 13b | **0.70** | 0.48 | 0.00 |

**BM25 recall of the oracle files (Table 3, p. 5)**

| Measure | 13k | 27k | 50k |
|---|---|---|---|
| Average | 29.58 | 44.41 | 51.06 |
| All oracle files retrieved | 26.09 | 39.83 | 45.90 |
| Any oracle file retrieved | 34.77 | 51.27 | 58.38 |

- At 27k, BM25 retrieves a superset of the oracle files for about 40% of tasks and none of them for almost half (p. 5).
- **The shortest context scores best even though recall rises with more context.** The paper concludes that "models are simply ineffective at localizing problematic code" in long contexts (p. 6).
- Model windows and oracle coverage (Table 4, p. 5): GPT-4 at 32,768 tokens covers the oracle context for 84.1% of instances; ChatGPT-3.5 at 16,385 covers 58.1%. Llama tokenization is 42% longer than GPT-4's.
- BM25 documents have the file path prepended so filename mentions in the issue can match (p. 30).
- All generation uses greedy decoding with one sample (p. 30).

**BM25 results (Table 5, p. 6)**

| Model | Full: % resolved / % apply | Lite: % resolved / % apply |
|---|---|---|
| Claude 3 Opus | 3.79 / 46.56 | 4.33 / 51.67 |
| Claude 2 | 1.97 / 43.07 | 3.00 / 33.00 |
| ChatGPT-3.5 | 0.17 / 26.33 | 0.33 / 10.00 |
| GPT-4-turbo | 1.31 / 26.90 | 2.67 / 29.67 |
| SWE-Llama 7b | 0.70 / 51.74 | 1.33 / 38.00 |
| SWE-Llama 13b | 0.70 / 53.62 | 1.00 / 38.00 |

**Oracle retrieval (Table 18, p. 26)**

| Model | % resolved / % apply |
|---|---|
| Claude 2 | 4.80 / 62.82 |
| ChatGPT-3.5 | 0.52 / 21.80 |
| GPT-4* (25% subset) | 1.74 / 34.00 |
| SWE-Llama 7b | 3.01 / 65.52 |
| SWE-Llama 13b | 3.97 / 66.78 |

**"Oracle"-collapsed** keeps only the edited lines ±15 (Table 6, p. 7):

| Model | Resolved | Applied |
|---|---|---|
| Claude 3 Opus | 9.39 | 48.00 |
| Claude 2 | 5.93 (up from 4.8 with full oracle files) | 68.18 |
| GPT-4 | 3.40 (up from 1.3) | 48.65 |
| ChatGPT-3.5 | 1.09 | 40.93 |

This is the cleanest evidence in the paper that **less but more relevant code in context beats whole files.**

**Other results**
- Figure 5 (p. 7): Claude 2's resolve rate falls as total input grows (<20k, 20–50k, 50–100k, >100k). **[uncertain]** The bar values are not readable in the extraction.
- Models solve different tasks. In the oracle setting Claude 2 solves 110 and SWE-Llama 13b solves 91, but Claude 2 solves only 42% of SWE-Llama's (p. 6).
- Per repository with the oracle (Table 19, p. 27): requests is easiest (Claude 2 15.91, SWE-Llama 7b 18.18); seaborn is 0 for every model.
- Time does not matter much (Table 7, p. 7; Table 21, p. 28). Claude 2 scores 4.87 before 2023 and 4.23 after, with no trend by year.
- SWE-Llama was trained on oracle context and **degrades badly with BM25 context**. It learned to edit every file it is shown (p. 7).
- SWE-Llama training (B.1, p. 25):
  - LoRA r=16, α=16, dropout 0.05, on the attention q/k/v/o projections
  - learning rate 6e-4, batch 32, up to 4 epochs
  - sequences over 30k tokens excluded, leaving about 10k instances
  - 7b trained in 20 h on 4 A100s; 13b in 47 h on 8 A100s

### 2.5 Patch format and model failures

**Diff vs whole file (p. 7)**
- Generating a diff beats rewriting the whole file: Claude 2 with the oracle scores 4.8% with diffs and 2.2% with whole files.
- On the shorter half of tasks it is 7.8% vs 3.9%.

**Patch formatting problems (Table 14, p. 24)**
- Share of patches that only applied after the harness repaired them: GPT-4 BM25 69.41%, ChatGPT-3.5 BM25 60.1%, Claude 2 oracle 24.98%, SWE-Llama 7b oracle 19.83%.
- Fine-tuning improved patch formatting.
- Longer outputs bring more hallucinations, style drift, and wrong long-range references (p. 28).

**Patch size, applied patches only (Table 8, p. 8)**

| | Total lines | Added | Removed | Functions | Files |
|---|---|---|---|---|---|
| Claude 2 | 19.6 | 4.2 | 1.9 | 1.1 | 1.0 |
| Its gold | 44.1 | 12.0 | 5.8 | 2.1 | 1.2 |
| All gold | 74.5 | 22.3 | 10.5 | 3.0 | 1.7 |

Models **under-generate**. Counting all patches, applied or not, the SWE-Llama patches are actually longer than gold (Table 24, p. 29).

**Outcomes of applied patches (Tables 22–23, p. 28–29)**

| | Claude 2 | SWE-Llama 13b |
|---|---|---|
| Applied | 1,078 | 1,196 |
| Resolved | 110 | 91 |
| Breaking resolved (F2P all pass, P2P broken) | 26 | 10 |
| Partially resolved | 15 | 10 |
| Work in progress | 20 | 16 |
| **No-Op** (0 F2P pass, P2P fine) | **471** | **672** |
| **Regression** (0 F2P pass, P2P broken) | **436** | **397** |

- Among unresolved patches, most pass no F2P test at all; 60–70% of those are No-Ops.
- Partial passes are rare. When they happen, the model changed an entity without accounting for the modules that depend on it (p. 27).
- The authors conclude this shows "the potential value of providing feedback via an execution environment that would allow models to run fixes against existing tests" (p. 28).

**Qualitative failure patterns (§5.1 on p. 8–9, App. F on p. 32–52)**
- Models "write primitive Python code and do not leverage existing third-party libraries or the rest of the codebase". They take a "greedy" approach that solves the literal problem, while gold patches make structural fixes.
- Examples:
  - HuberRegressor: a new `_validate_data` function instead of passing `dtype=` to the existing `check_X_y`.
  - matplotlib sharex: the model added `== 1 or == 0` checks; the gold patch widened the `check_in_list` values.
- The qdp case (p. 37–38): the model lower-cased a "root" regex that other patterns reuse, instead of compiling with `re.IGNORECASE`. That fails F2P and breaks P2P.
- The napoleon case (p. 8–9): the model edited the right function but hard-coded behaviour as if the config flag were always True instead of checking it.
- The kernel_pca case (p. 51–52): the model changed a return value that other code depends on, which broke 54 P2P-covered behaviours.
- Grounding the issue's jargon in codebase terms is a major difficulty (sphinx-11445, p. 50).
- Software-engineering metrics (C.7, p. 28–30): Claude 2's shorter patch for requests-4356 raised cyclomatic complexity from 3 to 5 in a widely used class. The gold patch added a new exception type instead.

**Prompt format (D.3, p. 30–32)**
- The prompt is: instructions, then `<issue>`, then `<code>` containing `[start of file] … [end of file]` blocks, then an example `<patch>`, then "generating a single patch file that I can apply directly to this repository using git apply".
- "Experiments using slightly more or fewer lines of instructions or examples seemed to not affect overall performance substantially" (p. 32).

---

## Part 3: What transfers to us

Our setup, for reference:
- Gemma 4 31B, INT4, 32k context
- a declarative ADK configuration
- `edit_file` works by old→new string replacement
- `read_file` returns 150 lines or 10k characters
- `run_command` output is cut at 5k characters
- about 6 minutes per task
- problem statements are PR titles
- median gold patch is 12 lines; 71% of gold patches touch one file

### 3.1 Ranked changes

1. **Syntax and name check after every edit, and never repeat a failed edit.**
   - Evidence: the linter gate is worth +3.0 (18.0 vs 15.0), and the full edit interface +7.7 over `sed` and redirection ([SA] Table 3, p. 6).
   - After one failed edit, the chance of eventual success drops from 90.5% to 57.2% (p. 32). Failed-edit loops are 23.4% of failures (p. 8).
   - Our `edit_file` has no linter, so add a check to the prompt, or as a skill script if the sandbox can read the repository:
     - `python -m pyflakes <file>`, or the exact flake8 selection `F821,F822,F831,E111,E112,E113,E999,E902` if flake8 is installed
     - otherwise at least `python -m py_compile <file>`. **[inference]** py_compile misses F821 undefined names, the django-14411 failure mode.
   - Add the paper's rule verbatim: "DO NOT re-run the same failed edit command." After a failed `edit_file`, re-read the ~20 lines around the target before trying again. This mirrors the finding that showing the current original snippet reduces stale-content edits (p. 19).
   - After 3 failed edits on the same spot, change strategy: re-read the whole function and rewrite it in one replacement. **[inference]** The data behind this: recoveries took about 2 attempts, while non-recoveries dragged on to 4–6 (p. 31–32).

2. **Keep reads narrow, about 100 lines or fewer, centered on the target.**
   - Evidence: a 100-line window beats both 30 lines and the full file (18.0 vs 14.3 and 12.7, Table 3); 200 lines is worse than 100 for GPT-4 in every setting (Table 5, p. 25).
   - [SB] points the same way: the 13k context beats 27k and 50k despite lower recall (Table 2); collapsing files to ±15 lines raises Claude 2 from 4.8 to 5.9 and GPT-4 from 1.3 to 3.4 (Table 6, p. 7).
   - Our `read_file` allows 150 lines, so tell the agent to request ranges of ≤100 lines anchored on a grep line number.
   - Never page through a file sequentially. The sympy failure is ~20 `scroll_down` calls into the budget limit (p. 72–92), and SWE-agent tip 3 says: "don't just use the scroll_down command multiple times … use goto" (p. 42).
   - Rule: "If the target isn't in the lines you read, grep inside the file (`grep -n 'def kind\|kind' file.py`) instead of reading the next chunk."

3. **Search in summarized form, capped at 50, and narrow on overflow.**
   - Evidence: summarized search 18.0 vs iterative 12.0, and iterative is worse than no search tool at 15.7 (Table 3). Results are capped at 50 with a "please narrow" message (p. 4, p. 20).
   - With `run_command` cut at 5k characters, prescribe a two-stage search:
     - `grep -rln --include='*.py' -e 'TERM' . | head -50` (files only, like `search_dir`)
     - then `grep -n -e 'TERM' path/file.py` (lines, like `search_file`)
   - Always use `-e` so a term starting with `-` isn't read as a flag. This is the pylint `--notes` failure, repeated twice (p. 60).
   - If the file list is long, add a directory or `class `/`def ` prefix. The sympy trajectory found the class with `search_file "class Derivative"` after vaguer queries failed (p. 79).
   - This supports our roadmap item 6 (`find_entities.py`): its output should be counts and paths, not raw grep dumps.

4. **Tell the agent that empty output means success.**
   - Evidence: without the message, agents "run additional, unnecessary commands to determine the effect of the prior action" (p. 43).
   - We can't change tool output. Add a prompt line: "A command or edit that prints nothing succeeded; do not re-check it with another command." Also tell it to use `cmd && echo OK` when it needs confirmation.

5. **Localize and reproduce first, then loop edit→run, and treat PASS_TO_PASS as part of the target.**
   - Evidence: every SWE-agent trajectory starts with reproduction or localization (p. 7). The loop from turn 5 on is edit→python (p. 30). Grading requires every P2P test to pass, a median of 51 per task ([SB] p. 3, p. 21). Of the applied but failed patches, 436/1,078 (Claude 2) were Regressions that broke P2P ([SB] Table 23, p. 29).
   - For PR-title tasks, repro scripts are often infeasible **[inference]**. Default to running the *existing* test module for the edited file: `pytest -x -q tests/…/test_<module>.py`. Add a small inline check when the title names behaviour.
   - Never submit untested. django-14411 failed after "we cannot run a Django server … proceed with submitting" (p. 115).

6. **Fix the root cause generally, and reuse what the codebase already has.**
   - Evidence: incorrect or overly specific implementations are 52.0% of failures ([SA] p. 8). [SB] finds models "do not leverage … the rest of the codebase" and take a greedy literal approach (p. 9). The concrete misses were `to_native_string` in requests-2317 ([SA] p. 56), `check_X_y(dtype=…)` ([SB] p. 34), `re.IGNORECASE` instead of editing a shared regex ([SB] p. 38), and checking the config flag instead of hard-coding it ([SB] p. 8–9).
   - Prompt checklist before editing:
     - (a) Grep for an existing helper or flag that already does this: `search_similar_code`, `grep -rn "def to_\|_str(" utils`.
     - (b) Check who calls the entity you change (`get_code_neighbors` or `grep -rn name`) so callers don't break. This is the kernel_pca P2P breakage ([SB] p. 52).
     - (c) Don't special-case the literal example from the title.

7. **Put a budget on turns and submit early; auto-submit what exists.**
   - Evidence: resolved runs have a median of 12 steps and 75% finish within 18 ([SA] p. 26). Unresolved runs average 21 steps. Agents that miss in turns 10–20 rarely recover (p. 27, p. 30). Raising the budget is "unlikely to substantially increase performance" (p. 8).
   - Submit resolves 14.3% vs 3.1% for runs cut off by cost (p. 38). Still, 20/286 resolved GPT-4 runs came from auto-submitted edits at the budget limit (Table 13), so **never end without calling `submit_patch` on whatever diff exists.**
   - This fits our ~6 minutes per task: a soft cap of about 20 tool calls, then verify and submit. It supports roadmap item 3 ("checkpoint and stop").

8. **Keep scratch files out of the diff.**
   - Evidence: agent patches are bigger than gold, "largely … attributed to additional reproduction code" ([SA] p. 36). The successful pattern ends with `rm` before `submit` (p. 32, p. 41).
   - Our grade is the git diff, so write repro scripts to `/tmp`, never inside the repository. **[inference]** A stray `test_*.py` could even be collected by pytest.
   - Also check `git status --short` or `git diff --stat` before `submit_patch`.

9. **Keep the context small: our stand-in for "collapse all but the last 5 observations".**
   - Evidence: last 5 observations 18.0 vs full history 15.0 (Table 3); 15.1 vs 14.1 on dev (Table 5).
   - ADK config can't run a custom history processor **[inference; also see 03 §A]**. The levers we do have:
     - small tool outputs (items 2 and 3)
     - pipe `head`/`tail` in `run_command`
     - a read-only localization sub-agent whose long exploration never enters the main context
   - This is also why Llama 3 at 8k failed in SWE-agent (p. 5). Our 32k is tight for the same reason.

10. **Build prompt tips from our own failures, and state the tool format concisely.**
    - Evidence: tips from failure analysis are "surprisingly effective" (p. 41). The demo is worth only +1.7 on Lite, but in Shell-only it lifts 7.33 to 11.00 (Table 1), and the authors believe demos mainly teach format (p. 41).
    - A full demonstration trajectory would cost thousands of tokens of our 32k. Prefer 1–2 tiny worked tool-call examples, especially `edit_file` with exact indentation. SWE-agent repeats the indentation warning in both the system and instance prompts (p. 39, p. 42).
    - A/B one short demo only if format errors show up in logs.

11. **Temperature: weak evidence for low.** GPT-4 scored 15.1 at T=0.0 vs 12.4 at T=0.2; Opus tied ([SA] Table 5, p. 25). [SB] used greedy decoding throughout (p. 30). This is weak and model-specific; keep roadmap item 7 as an A/B and don't assume the answer.

12. **Titles only: ground the jargon and keep given names.**
    - SWE-bench **excluded** tasks whose tests call new names introduced by the fix (p. 16). Our hidden PR tests may not be filtered that way **[uncertain; we don't know the competition's filtering]**.
    - If the PR title or description names a function, parameter, flag, or class, use that exact spelling.
    - Map the title's terms to code identifiers via grep before editing. This is the sphinx-11445 lesson ([SB] p. 50).

### 3.2 What does NOT transfer, and why
- **The custom commands themselves** (`open`/`goto`/`scroll`/`edit n:m`, a stateful viewer): our tools are fixed. Only their behaviour can be copied, via prompt rules and skill scripts. Line-range editing doesn't apply to our string-replace `edit_file`. SWE-agent's `edit` is closer to our regex mode, but its benefit came from the lint guard and the automatic re-display, not from line numbers.
- **The absolute numbers.** GPT-4 Turbo and Claude 3 Opus had 128–200k context and a $4 budget, roughly 30–40 turns (p. 30). Our 32k window and ~6 minutes per task allow fewer, smaller turns. The *direction* of the ablations should carry over; the magnitudes may not.
- **Pass@k gains** (17.94 → 32.67 at k=6, p. 35): we have one submission per task and no oracle to choose between attempts. Only relevant if a self-verification step picks among samples, which our time budget likely can't afford **[inference]**.
- **SWE-bench's retrieve-then-patch baselines and diff-format results** (4.8% diff vs 2.2% whole file): we edit interactively and the harness takes the git diff, so we never write unified diffs. The one lesson that carries over: never use `write_file` to rewrite an existing file; use targeted `edit_file` replacements.
- **SWE-Llama fine-tuning recipe** (r=16 attention-only LoRA, trained on oracle context): the useful warning is its **sensitivity to context distribution** (p. 7). Any LoRA we train must be trained on trajectories from *our* scaffold and tool outputs, not on oracle-file patch generation. The hyperparameters are a reasonable starting point only.
- **Repository and time breakdowns, image issues, and cyclomatic-complexity metrics:** our repositories are private and different; nothing to act on.
- **The format-error machinery** (removing malformed turns, early exit after 3): ADK handles tool-call parsing, and we can't rewrite history declaratively.
- **"Always reproduce first"** (tip 1): SWE-bench issues average 195 words, often with repro code. Our PR titles usually give no repro, so a repro-first rule could waste turns. Replace it with "run the nearest existing tests first" (item 5).
