# 06 — Why the agent fails: data-only failure analysis (2026-09-30)

Sources: `data/tasks.jsonl` (129 dev tasks), Kaggle logs `run1_full.log`/`run2_full.log`/`run3_full.log`
(21 tasks x 6 variants = 126 task-runs; the logs hold one `RESULT` line per task plus harness warnings:
`agent timed out`, `exceeded turns budget`, `Reached maximum continuation nudges`, vLLM
`ContextWindowExceededError`; no per-step traces), and three step-by-step traces pasted in chat:
v3.1 anchor on 7 tasks (2026-09-29 15:44), v4 anchor T0.2 on 9 tasks (16:24), and the organizers' sample
agent on 2 tasks (09-25). Scripts used: `scripts/task_stats.py` (existing) plus ad-hoc parsing; numbers
below are reproducible from the files named.

Exit-code legend used throughout (from the official harness guide and the RESULT lines): `0` resolved;
`1` pytest ran and failed; `2` pytest could not collect (import error: required symbol/module missing or
patch broke an import); `-1` no verification (no patch, agent crashed/timed out/nudged out); `124`
verification hung (agent patch caused an infinite loop in the tests).

## A. Gold-patch profile of the 129 dev tasks

Identifier matching: "strict" = backticked tokens, snake_case, CamelCase, dotted names and `*.py`
paths taken from the problem statement, matched against the +/- lines of the gold patch. "Loose" = any
word of 3+ chars minus ~150 stopwords (over-counts: `Console`, `Table` etc. hit almost anything).

| repo | n | med files (non-test) | med +/- lines | 1 file | <=15 lines | <=30 lines | stmt names gold file path | stmt names a changed/enclosing def or class | strict id in gold hunk | loose id in hunk | feature title | touches docs_src/ | multi-file | creates new file | title-only stmt (<80 chars after URL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fastapi | 67 | 1 | 18 | 43 (64%) | 33 (49%) | 41 (61%) | 8 (12%) | 16 (24%) | 42 (63%) | 57 (85%) | 17 (25%) | 15 (22%) | 24 (36%) | 10 | 2 |
| rich | 48 | 1 | 9 | 37 (77%) | 29 (60%) | 35 (73%) | 2 (4%) | 8 (17%) | 14 (29%) | 32 (67%) | 1 (2%) | 0 | 11 (23%) | 1 | 23 |
| requests | 13 | 1 | 4 | 11 (85%) | 11 (85%) | 13 (100%) | 0 | 6 (46%) | 6 (46%) | 10 (77%) | 1 (8%) | 0 | 2 (15%) | 0 | 1 |
| httpx | 1 | 7 | 79 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| **all** | **129** | **1** | **12** | **91 (71%)** | **73 (57%)** | **89 (69%)** | **10 (8%)** | **31 (24%)** | **63 (49%)** | **100 (78%)** | **19 (15%)** | **15 (12%)** | **38 (29%)** | **11** | **26 (20%)** |

Size buckets (+/- lines, non-test files): <=15: 73, 16-50: 27, 51-150: 18, >150: 11. Feature titles are
3 of the 11 >150-line patches; 6 fastapi statements are PR-template boilerplate with an empty
Description. Statement length: <300 chars 55, 300-1000 41, >=1000 33 (the long ones are mostly template).

**Cheap tasks** (1 non-test file, <=15 changed lines, statement names the file, a def/class, or a strict
identifier in the hunk): **37/129 (29%)** — fastapi 20, requests 8, rich 9, httpx 0. With loose
identifiers: 50/129 (39%) — fastapi 26, requests 8, rich 16. Relaxing to <=30 lines: 43 strict.
Strict list: fastapi_15589 13920 14794 14786 14492 14479 14463 12942 14458 9753 5077 13207 14360 14356
14301 14791 14297 14303 14616 11194; requests_7502 7433 7427 7315 7328 6629 6589 6592; rich_3882 3894
3905 3518 3454 3471 3278 2725 3006. Loose adds e.g. rich_4077 4075 3718 3472 3470, fastapi_14349 14455 14430 14361 15763.

Of the 21 Kaggle-tested tasks only **4 are cheap** (loose: rich_4077, rich_4075, rich_3718, fastapi_15589;
strict: fastapi_15589, requests_7502). **Both tasks ever solved (rich_4077, rich_3718) are in the cheap
set.** The other 17 tested tasks include 9-file rich_4070 (128 lines), 9-file fastapi_15030 (560 lines),
7-file httpx_3672, a 216-line new script (fastapi_15661), and 8 rich tasks whose statement is a title plus
an issue URL that the agent cannot open (rich_4079 4076 4075 4006 3934 3944 3942 3938). Rich is 37% of the
dev set and 23/48 of its statements are title-only: the hidden set will be similar, so ~20% of tasks give
the model nothing but 2-4 words.

Gold vs tested-task facts used below: rich_4077 gold = 3 lines appended to `FileProxy` in
`rich/file_proxy.py`; rich_3944 gold = one token (`return 0` -> `return 1`) in `rich/cells.py`;
fastapi_15589 gold = one added line in `request_params_to_args` (`fastapi/dependencies/utils.py:826`),
a function that does not contain the term `convert_underscores`; fastapi_15588 hidden test asserts the
exact message `SSE 'event' must be a single line`, a phrase absent from the statement; requests_7505
statement says "two other places this was missed in" and gold edits three call sites.

## B. Outcome per task and variant (21 tasks x 6 variants)

Cell = category `[patch chars / tool calls / seconds]`. Categories: 1 wrong file, 2 wrong place,
3 wrong semantics/wording, 4 edit-tool failure loop, 5 repeat-command loop (>=33 of 35 calls used),
6 timed out before submit, 7 no patch (gave-up = explicit empty `submit_patch`; turns = 45-turn budget;
ctx = 32k context overflow crash; nudged), 8 solved. "wrong" = non-empty patch that failed tests, split
into 1/2/3 only where a trace shows the edit (marked *). `anchor@r1`/`anchor@r2` are the same T0.2 config
in runs 1 and 2 (run 2 has the v4.1 "Last result / Next" prompt).

| task | anchor@r1 T0.2 | anchor-think | anchor@r2 T0.2 v4.1 | anchor-t1 T1.0 | anchor-t1-think | anchor-t1-short (3 min/20 calls) |
|---|---|---|---|---|---|---|
| rich_4070 (9 files) | 7 gave-up+5* [0/29/89] | wrong+6 [1464/14/245] | wrong+5 [2258/33/97] | 7 gave-up [0/32/100] | wrong+6 [1845/26/247] | wrong [1201/19/69] |
| rich_4077 (cheap) | wrong [399/30/147] | wrong [1319/17/214] | 2* wrong place (console.py) [768/34/228] | **8 solved** [423/17/70] | **8 solved** [409/34/205] | wrong [698/19/73] |
| rich_4079 (title-only) | 7 ctx-crash [0/19/44] | 6 [0/27/241] | 7 ctx-crash / 1* [0/20/53] | 6 [0/34/241] | 6 [0/33/242] | 7 gave-up [0/19/44] |
| rich_4076 (title-only) | 7 gave-up+5 [0/34/42] | 6 [0/25/241] | 7 gave-up+5 [0/34/46] | 7 gave-up+5 [0/34/53] | 6 [0/2/242] | 7 gave-up [0/19/32] |
| rich_4075 (cheap, title-only) | 7 gave-up+5 [0/34/72] | wrong [554/32/177] | 7 gave-up+5 [0/34/106] | wrong+5 [345/34/106] | 6 [0/24/242] | wrong [510/20/44] |
| rich_4006 | 6 [0/7/242] | 6 [0/6/244] | 6 [0/3/246] | 3 hang exit124 [830/28/519] | 6 [0/7/242] | 3 hang exit124 [1121/18/457] |
| rich_3718 (cheap) | 7 turns [0/30/150] | **8 solved** [767/10/105] | 7 turns [0/32/175] | 7 turns [0/6/178] | 7 nudged [0/5/79] | 7 turns [0/10/88] |
| rich_3934 (title-only) | 7 turns [0/30/147] | 6 [0/6/241] | 7 gave-up+5 [0/33/170] | wrong+5 [408/33/184] | 6 [0/3/242] | 7 gave-up [0/19/137] |
| rich_3953 | wrong [1058/24/157] | 6 [0/20/241] | wrong+5 [913/34/125] | wrong+5 [723/34/81] | 6 [0/8/242] | 7 gave-up [0/20/40] |
| rich_3944 (1-token gold) | 7 gave-up+5 [0/34/49] | wrong+6 [794/27/243] | wrong+5 [6708/34/152] | wrong [7143/21/105] | 6 [0/18/242] | wrong [1053/20/104] |
| rich_3942 | wrong [741/32/125] | 6 [0/15/241] | 6 [0/26/247] | 7 gave-up+5 [0/35/141] | 6 [0/19/242] | 6 [0/17/181] |
| rich_3938 | 7 gave-up+5 [0/33/127] | 6 [0/35/241] | 7 gave-up+5 [0/34/118] | 7 gave-up+5 [0/33/106] | 6 [0/17/243] | wrong [596/19/66] |
| fastapi_15661 (216-line new file) | 6 [0/27/245] | 6 [0/15/242] | 7 gave-up+5* [0/34/69] | wrong exit2 [1466/29/104] | 6 [0/19/246] | wrong exit2 [533/19/33] |
| fastapi_15588 | 3* wording +4+5 [1300/35/162] | 6 [0/19/242] | 3* wording +4+5 [1648/34/194] | 6 [0/3/242] | 6 [0/11/245] | 6, 0 calls [0/0/182] |
| fastapi_15589 (cheap) | 7 gave-up / 2* [0/26/248] | 6 [0/15/242] | 7 gave-up / 2*+5 [0/28/240] | 7 gave-up+5 [0/35/170] | 6 [0/22/245] | 6, 0 calls [0/0/182] |
| fastapi_15030 (9 files) | 7 gave-up+5* [0/34/82] | 6 [0/11/242] | 7 gave-up+5* [0/34/97] | wrong exit2 [592/29/62] | 6 [0/16/245] | wrong exit2 [1366/18/80] |
| fastapi_14962 (3 files) | wrong exit2 [776/28/91] | 6 [0/24/242] | 7 none [0/35/118] | wrong exit2 [970/32/79] | 6 [0/23/245] | 7 gave-up [0/18/38] |
| fastapi_15280 (new method+docs_src) | 7 gave-up+5 [0/34/51] | wrong exit2+5 [5619/35/220] | 7 gave-up [0/31/87] | 7 gave-up+5 [0/35/97] | 7 gave-up+5 [0/35/217] | wrong exit2 [1761/20/74] |
| httpx_3672 (7 files) | wrong exit2 [879/29/80] | 6 [0/14/241] | 7 gave-up+5 [0/34/52] | wrong exit2 [1106/27/228] | 6 [0/21/241] | wrong exit2 [841/20/67] |
| requests_7505 (3 call sites) | wrong [1049/21/145] | 6 [0/12/241] | 3* incomplete [1049/28/174] | wrong [1049/32/229] | 6 [0/6/241] | wrong [1049/16/107] |
| requests_7502 (cheap, 3-line gold) | wrong+5 [615/34/236] | 6 [0/24/241] | 7 gave-up+5* / wrong [615/32/211] | wrong+5 [615/35/261] | 6 [0/13/241] | wrong+6 [1189/9/255] |

Totals over the 126 cells: solved 3 (2.4%); timed out before submit 41 (33%); explicit empty submit
("gave-up") 29 (23%); non-empty wrong patch 42 (33%, of which 11 exit 2 = required symbol never
created or import broken, 2 verification hangs); turn budget 5; context crash 2; nudged out 1;
other no-patch 1. Per variant:

| variant | solved | non-empty patches | timeouts (>=235 s) | >=33 of 35 calls (loop signature) | avg calls | avg s |
|---|---|---|---|---|---|---|
| anchor T0.2 run1 | 0 | 8 | 4 | 8 | 28.8 | 130 |
| anchor T0.2 run2 (v4.1 prompt) | 0 | 7 | 3 | 13 | 30.5 | 143 |
| anchor-think T0.2 | 1 | 6 | 17 | 2 | 19.2 | 230 |
| anchor-t1 T1.0 | 1 | 12 | 4 | 10 | 28.5 | 160 |
| anchor-t1-think T1.0 | 1 | 2 | 18 | 3 | 17.2 | 232 |
| anchor-t1-short (3 min/20) | 0 | 12 | 2 | n/a | 16.1 | 112 |

What the traces show (v4 anchor T0.2 = the `anchor` config; loop = longest run of byte-identical calls):

| task | calls | repeated calls | longest identical run | edit ok/fail | what happened vs gold |
|---|---|---|---|---|---|
| fastapi_15588 | 31 | 23 | 9 (same repro) | 3/4 | Right file and place. Added `_check_sse_field_no_newlines` + `AfterValidator` on `id` and `event` = gold semantics, but message text differs from the test's `match="SSE 'event' must be a single line"` -> cat 3. That phrase is not in the statement; no prompt rule converts it. |
| fastapi_15589 | 34 | 17 | 15 (same repro, always 200) | 0/0 | Found `dependencies/utils.py` via `convert_underscores` (line 536), viewed `sed -n 810,830` (gold hunk is at 826-829, i.e. just below), never viewed it, then reran a passing repro 15x and submitted empty with "already rejects underscores". cat 2 + 5 + gave-up. |
| fastapi_15030 | 35 | 28 | 25 (`grep -rln EventSourceResponse`) | 0/0 | 25 identical greps for a symbol that does not exist (feature task). Empty submit. 9-file gold; unrealistic anyway. |
| rich_4070 | 34 | 12 | 13 (`grep -n -E "from \. (pretty|scope)"`) | 0/0 | Loop on a regex that can never match, empty submit. 9-file gold. |
| rich_4077 | 31 | 7 | 1 | 1/0 | Edited `Console.is_terminal` (`callable(isatty)`) in console.py; gold appends `isatty()` to `FileProxy`. Ran `tests/test_console.py` (passes) and submitted: cat 2. The v3.1 trace found the right file and the exact gold 2-liner but `edit_file` failed 7x in a row (cat 4). T1.0 variants solved it (423/409 chars ~ gold 231 + header). |
| rich_4079 | 32 | 6 | 2 | 0/0 | Title "Inline table code": searched `rich/table.py`; gold is `rich/markdown.py` `on_text` -> cat 1. T0.2 runs on Kaggle crashed the 32k context at 19-20 calls (repeated 150-line `read_file`s). |
| requests_7505 | 36 | 16 | 3 | 5/2 | Added a `is_supports_read` helper and used it in `_encode_params` only; gold (`has_read`) also patches `_encode_files` and `prepare_body`, and the statement says "two other places". Hidden test posts `data=ReadProxy()` through `prepare_body` -> cat 3 incomplete. First edit broke syntax (py_compile error), repaired via the python fallback. |
| requests_7502 | 33 | 23 | 12 (same repro) | 0/0 | Read `_encode_files` 3x (gold is 1 line there), repro used `isinstance(x, _SupportsRead)` which is True for `__getattr__` proxies, concluded "already correct", empty submit. On Kaggle 3 variants produced a 615-char patch (gold is 604 chars) that still failed: either the one-liner differs or `tests/test_requests.py` errors in the sandbox (the trace shows `.........E` on that file). Cannot be settled from the logs; see C5. |
| httpx_3672 | 20 | 8 | 3 | 0/0 | Read `_parsers.py` in full twice (6 `read_file`s), then a repro that starts a server and blocks 7 s per call. 7-file gold. |
| v3.1 rich_4070 | 45 | 28 | 11 | 2/1 | Same file read 10x (150 lines each), 10x `submit_patch`, turns exceeded. |
| v3.1 fastapi_15589 | 8 | 5 | 4 | 0/0 | Garbled `<|tool_call>` 4x, 3 nudges, no patch. |

Cross-checks against the RESULT-only cells: the "gave-up+5" cells (34-35 calls, 0 chars, 40-170 s)
match the trace pattern "identical command until the budget warning, then empty submit"; the
`anchor-think` / `anchor-t1-think` columns are dominated by the 4-minute cap (15 and 17 timeouts), with
5-20 s per thinking step; `anchor-t1-short` produced 12 patches in 112 s average and solved none.

## C. Five mechanical changes, ranked by what the data says they convert

Honest ceiling first: across 126 cells only rich_4077 and rich_3718 were ever solved, each by one T1.0
or thinking variant, never by the same variant. The best single variant is 1/21 (0.048); a hidden set of
~120 tasks at the dev "cheap" rate (29-39%) has 35-47 tasks a 31B model could plausibly solve, so the
LB top of 0.17 is consistent with an agent that converts about half of the cheap ones.

1. **Sampling + output budget: keep T1.0 / thinking off (already in v4.1), and cut `max_output_tokens`
   8192 -> 4096 in `configs/sampling_t1.yaml`.** Data: T0.2 produced 7-8 non-empty patches and 8-13
   loop-signature runs per 21; T1.0 produced 12 patches and the only non-thinking solve (rich_4077, 2 of 3
   T1.0-based variants). Thinking on cannot be capped (`thinking_budget` is dropped by the bridge,
   `research/05_official_harness.md` §0.3) and timed out on 15/21 and 17/21 tasks, which the 12-hour
   scorer budget cannot absorb (129 x 4 min is already 8.6 h). The 4096 output cap raises the usable
   history from 24.5k to 28.6k tokens; the largest patch seen (5619 chars, fastapi_15280) fits. Converts
   directly: rich_4077 (already), removes the 2 context crashes (rich_4079 x2, exit -1 loses any patch).
   Does not convert rich_4079 itself (title-only task).

2. **Edit protocol: for an added method or function, append with `cat >> path <<'EOF'` (or the python
   replace script) instead of `edit_file`; view the exact lines with `sed -n` in the call immediately
   before any `edit_file`; after 1 failed edit switch to the script, never a third `edit_file`.** Data:
   edit failures in traces: rich_4077 v3.1 7 consecutive failures on a fix identical to gold (the file
   ends with `fileno`, so `cat >>` would have applied it), fastapi_15588 4 failures, requests_7505 2
   failures with one syntax break. Converts: rich_4077 (v3.1 config) — the only trace where a correct
   edit was lost to tooling. rich_4077's gold is an end-of-file append; 10 of the 37 strict-cheap golds
   are pure additions with no deleted line (fastapi_15589 13920 12942 14791 14297, rich_3894 3471 3278,
   requests_6629 6589), the case where `cat >>`/`python -` insertion is safest.

3. **Repro rule: a repro that passes is evidence against the repro, never against the task.** Prompt text:
   "Every task's hidden test fails on the current code by construction. If your script shows the
   behaviour already works, your script does not exercise the case; do not run it again, do not submit
   empty, make the change the title asks for." Data: 29/126 cells are explicit empty submits, 8 of them
   after a passing repro loop in the traces (fastapi_15589 15x, requests_7502 12x, fastapi_15588 9x,
   rich_4070). Convertible with certainty: none provable, because the model must still find the lines;
   the closest are fastapi_15589 (gold 4 lines, 5 lines below the last region it viewed) and
   requests_7502 (gold 3 lines in a function it read three times). The same rule must forbid
   `submit_patch` with `patch_size: 0`: a non-empty wrong patch scores the same as an empty one, and an
   empty patch can never score.

4. **Deterministic locate helper as a skill script (`run_skill_script locate.py "<terms>"`)** that, for
   each term of the title and every backticked identifier, prints matching files ranked by hit count and
   the enclosing `def`/`class` with line ranges, in one tool call. Data: in the 9 v4 traces the agent
   spent 16-28 of ~33 calls on grep/read (fastapi_15030 25 identical greps, rich_4070 13, fastapi_15589
   17 repeats) and viewed an outline only once. The gold function is nameable from the statement in 31/129
   tasks (24%) and a strict identifier lands in the gold hunk in 63/129 (49%); for those the helper
   returns the target in one call. Would have pointed at the gold region for fastapi_15589
   (`request_params_to_args` is the only function handling both `processed_keys` and header aliases)
   and rich_4079 (terms `inline`, `code`, `table` all hit `rich/markdown.py`, which the agent never
   opened). Whether the model then writes the right lines is not shown by the data.

5. **Verify the requests test environment before spending budget on it: run the harness verification
   with the gold patch of requests_7502 (`swegemma eval --skip-agent-patch` on that task).** Data: 3
   independent variants produced a 615-char patch for a 604-char gold one-liner and all failed with exit
   1; the trace shows `tests/test_requests.py` erroring (`.........E`) inside the sandbox. If gold fails
   there too, requests tasks (13/129 = 10%, 8 of them cheap) are unscorable and the agent should stop
   after one plausible edit (<=10 calls) instead of the 21-35 calls it spends now. If gold passes, the
   615-char patch differs from gold and item 3 applies. This is the cheapest experiment on the list.

Not supported by the data: raising `max_tool_calls` (solves used 10, 17 and 34 calls; loops fill any
budget), raising `max_turns` (5 turn-exhausted cells are all rich_3718/rich_3934 at T0.2/T1.0 with an
empty tree), the "Last result / Next" line (anchor run2 had more loop-signature runs than run1, 13 vs 8),
and the short prompt (12 patches, 0 solves, 2 tasks with 0 tool calls in 182 s).
