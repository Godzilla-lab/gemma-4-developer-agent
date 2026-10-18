# Failure analysis: top15-t6-think on rich (48) + requests (13), Kaggle 4xL4, 2026-10-14

## Findings
- Resolved 13/61 locally. Exit codes come from the local verifier; 8 requests gold patches fail locally (forum 743973).
- **Biggest bucket: TIMEOUT_NOEDIT, 20 of 48 failures.** The agent hit the 6-minute cap without editing any source file.
  Every one of these called the `code_analyzer` sub-agent, which used a median **260 s of the 360 s budget**.
  15 of the 20 had already read the gold file.
- WRONG_FILE, 12: in 7 of them the only "edit" was a leftover `repro.py` / `reproduce_issue.py` in /workspace. Those are no-source-edit runs too,
  and the analyzer took a median 190 s. A stray scratch file also becomes part of the graded patch.
- PASS, 13, and WRONG_FIX, 14: analyzer time median 11 s; first source edit at a median of 140-180 s.
- Failures with no source edit at all: 27 of 48 (56%).

## Change under test (one variable)
`top15-t6-think-noan`: the same bundle without the `code_analyzer` sub-agent, and with its one prompt line removed.
Kaggle run: godzilla1215/gemma-fa-rich-noan, on the same 61 tasks. Submit only if it fixes more tasks than it breaks.


| label | requests | rich | total |
|---|---|---|---|
| TIMEOUT_NOEDIT | 2 | 18 | 20 |
| WRONG_FIX | 8 | 6 | 14 |
| PASS | 1 | 12 | 13 |
| WRONG_FILE | 2 | 10 | 12 |
| EDIT_LOOP | 0 | 2 | 2 |

Failures: 48/61. Of these, the agent read or grepped a gold file in 41 (85%): "found it, did not fix it" vs "never found it".

| id | label | read gold | edited | gold | calls | max repeat | s | exit |
|---|---|---|---|---|---|---|---|---|
| rich_3676 | EDIT_LOOP | y | /tmp/repro.py, rich/traceback.py | rich/default_styles.py, rich/traceback.py | 44 | 12 | 362 | -1 |
| rich_4070 | EDIT_LOOP | y | rich/logging.py | rich/_emoji_replace.py, rich/console.py, rich/emoji.py, rich/logging.py | 43 | 19 | 368 | 1 |
| requests_6644 | PASS | y | repro.py, src/requests/models.py | src/requests/adapters.py | 29 | 2 | 363 | 0 |
| rich_2725 | PASS | y | repro.py, rich/table.py | rich/table.py | 18 | 3 | 365 | 0 |
| rich_2943 | PASS | y | rich/style.py | rich/style.py | 47 | 7 | 359 | 0 |
| rich_3006 | PASS | y | rich/repr.py | rich/repr.py | 16 | 2 | 66 | 0 |
| rich_3067 | PASS | y | rich/highlighter.py | rich/highlighter.py | 53 | 5 | 349 | 0 |
| rich_3454 | PASS | y | rich/highlighter.py | rich/highlighter.py | 50 | 4 | 342 | 0 |
| rich_3518 | PASS | y | rich/table.py | rich/table.py | 28 | 3 | 189 | 0 |
| rich_3718 | PASS | y | rich/panel.py | rich/panel.py | 16 | 1 | 207 | 0 |
| rich_3777 | PASS | y | repro.py, rich/console.py | rich/console.py, rich/diagnose.py | 73 | 5 | 365 | 0 |
| rich_3882 | PASS | y | rich/prompt.py | rich/prompt.py | 22 | 3 | 98 | 0 |
| rich_3894 | PASS | y | rich/_inspect.py | rich/_inspect.py | 15 | 2 | 134 | 0 |
| rich_3905 | PASS | y | rich/progress.py | rich/progress.py | 24 | 4 | 124 | 0 |
| rich_4077 | PASS | y | rich/file_proxy.py | rich/file_proxy.py | 36 | 4 | 300 | 0 |
| requests_7328 | TIMEOUT_NOEDIT | y |  | src/requests/sessions.py | 14 | 1 | 361 | -1 |
| requests_7427 | TIMEOUT_NOEDIT | y |  | src/requests/utils.py | 6 | 2 | 361 | -1 |
| rich_3043 | TIMEOUT_NOEDIT | y |  | rich/_export_format.py | 13 | 1 | 362 | -1 |
| rich_3105 | TIMEOUT_NOEDIT | n |  | rich/_export_format.py | 26 | 4 | 362 | -1 |
| rich_3180 | TIMEOUT_NOEDIT | y |  | rich/_wrap.py, rich/cells.py | 18 | 1 | 362 | -1 |
| rich_3278 | TIMEOUT_NOEDIT | y |  | rich/ansi.py | 9 | 2 | 362 | -1 |
| rich_3469 | TIMEOUT_NOEDIT | n |  | rich/markdown.py | 10 | 1 | 365 | -1 |
| rich_3471 | TIMEOUT_NOEDIT | y |  | rich/text.py | 28 | 2 | 362 | -1 |
| rich_3472 | TIMEOUT_NOEDIT | y |  | rich/pretty.py | 17 | 1 | 362 | -1 |
| rich_3480 | TIMEOUT_NOEDIT | y |  | rich/text.py | 5 | 1 | 362 | -1 |
| rich_3506 | TIMEOUT_NOEDIT | y |  | rich/segment.py | 10 | 1 | 362 | -1 |
| rich_3521 | TIMEOUT_NOEDIT | y |  | rich/segment.py | 13 | 2 | 363 | -1 |
| rich_3535 | TIMEOUT_NOEDIT | y |  | rich/cells.py, rich/segment.py | 14 | 1 | 362 | -1 |
| rich_3772 | TIMEOUT_NOEDIT | y |  | rich/traceback.py | 13 | 1 | 363 | -1 |
| rich_3782 | TIMEOUT_NOEDIT | y |  | rich/syntax.py | 17 | 1 | 362 | -1 |
| rich_3930 | TIMEOUT_NOEDIT | y |  | rich/__main__.py, rich/_cell_widths.py, rich/_unicode_data/__init__.py, rich/_unicode_data/_versions.py | 13 | 1 | 362 | -1 |
| rich_3934 | TIMEOUT_NOEDIT | y |  | rich/live.py, rich/live_render.py | 11 | 1 | 362 | -1 |
| rich_3935 | TIMEOUT_NOEDIT | n |  | rich/table.py | 14 | 2 | 362 | -1 |
| rich_3944 | TIMEOUT_NOEDIT | n |  | rich/cells.py | 19 | 3 | 362 | -1 |
| rich_4075 | TIMEOUT_NOEDIT | n |  | rich/console.py | 87 | 69 | 362 | -1 |
| requests_6757 | WRONG_FILE | n | README.md | src/requests/compat.py, src/requests/utils.py | 49 | 8 | 428 | 1 |
| requests_7502 | WRONG_FILE | y | reproduce_issue.py | src/requests/models.py | 22 | 2 | 436 | 1 |
| rich_3052 | WRONG_FILE | y | repro.py | rich/prompt.py | 44 | 11 | 364 | 1 |
| rich_3061 | WRONG_FILE | y | repro.py, repro_len.py | rich/text.py | 52 | 2 | 365 | 1 |
| rich_3063 | WRONG_FILE | y | reproduce_issue.py | rich/markup.py | 139 | 63 | 365 | 1 |
| rich_3064 | WRONG_FILE | y | repro.py, repro_align.py, repro_table_element.py | rich/markdown.py | 82 | 32 | 365 | 1 |
| rich_3468 | WRONG_FILE | y | /tmp/repro.py | rich/console.py | 183 | 87 | 362 | -1 |
| rich_3470 | WRONG_FILE | y | reproduce_issue.py | rich/console.py | 57 | 17 | 366 | 1 |
| rich_3938 | WRONG_FILE | y | reproduce_issue.py | rich/console.py, rich/segment.py | 20 | 1 | 365 | 1 |
| rich_3953 | WRONG_FILE | y | reproduce_zwj.py | rich/cells.py | 33 | 18 | 365 | 1 |
| rich_4076 | WRONG_FILE | n | rich/pretty.py | rich/ansi.py | 54 | 2 | 364 | 1 |
| rich_4079 | WRONG_FILE | y | /tmp/repro.py, /tmp/test_text.py | rich/markdown.py | 75 | 2 | 362 | -1 |
| requests_6589 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 22 | 2 | 299 | 1 |
| requests_6592 | WRONG_FIX | y | src/requests/status_codes.py | src/requests/status_codes.py | 23 | 2 | 196 | 1 |
| requests_6629 | WRONG_FIX | y | src/requests/exceptions.py | src/requests/exceptions.py | 26 | 2 | 370 | 1 |
| requests_7205 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 15 | 1 | 117 | 1 |
| requests_7309 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 16 | 2 | 122 | 1 |
| requests_7315 | WRONG_FIX | y | src/requests/adapters.py | src/requests/adapters.py | 43 | 5 | 363 | 1 |
| requests_7433 | WRONG_FIX | y | src/requests/models.py | src/requests/models.py | 39 | 3 | 282 | 1 |
| requests_7505 | WRONG_FIX | y | repro.py, repro_proxy.py, repro_verify.py, repro_verify_2.py | src/requests/_types.py, src/requests/models.py | 52 | 4 | 436 | 1 |
| rich_3130 | WRONG_FIX | y | rich/markdown.py | rich/markdown.py | 31 | 3 | 320 | 1 |
| rich_3296 | WRONG_FIX | y | rich/syntax.py | rich/syntax.py | 34 | 4 | 231 | 1 |
| rich_3486 | WRONG_FIX | y | rich/traceback.py | rich/default_styles.py, rich/syntax.py, rich/traceback.py | 40 | 2 | 365 | 1 |
| rich_3675 | WRONG_FIX | y | rich/console.py | rich/console.py, rich/diagnose.py | 18 | 1 | 159 | 1 |
| rich_3942 | WRONG_FIX | y | repro.py, rich/default_styles.py | rich/default_styles.py, rich/markdown.py | 43 | 3 | 365 | 1 |
| rich_4006 | WRONG_FIX | y | repro.py, rich/cells.py | rich/cells.py | 23 | 4 | 300 | 1 |

## A/B result: no-analyzer variant (gemma-fa-rich-noan, same 61 tasks), 2026-10-15

| | with analyzer | no analyzer |
|---|---|---|
| PASS | 13 | 14 |
| TIMEOUT_NOEDIT | 20 | **3** |
| no source edit at all | 27 | 16 |
| WRONG_FIX | 14 | 21 |
| WRONG_FILE | 12 | 16 (12 of these only touched a scratch `repro.py`) |

- Fixed 3 (rich_3043, rich_3472, rich_4079); broke 2 (rich_3777, rich_4077, both WRONG_FIX). Net +1, which is within noise.
- Removing the analyzer gets the agent editing: timeouts drop from 20 to 3, and the first source edit comes at a median of about 75 s on passing tasks.
  The failures move into WRONG_FIX and scratch-file-only runs, which are now the biggest buckets.
- Full per-task table: docs/failure_analysis_2026-10-15_rich_noan.md

## A/B result: "rules" variant (gemma-fa-rich-rules, same 61 tasks), 2026-10-18

Caveat: rules uses thinking 512, while the noan dev run used thinking 1024.

| | with analyzer | noan | noan + rules |
|---|---|---|---|
| PASS | 13 | 14 | **16** |
| WRONG_FIX | 14 | 21 | 18 |
| WRONG_FILE | 12 | 16 | 16 |
| repro files left in /workspace | - | 24 | **0** |
| failures with no source edit | 27 | 16 | 16 |

- Against noan, rules fixed 5 tasks (rich_3278, rich_3470, rich_3777, rich_4075, rich_4077) and broke 3 (rich_3472, rich_3882, rich_4079): net +2.
- The /tmp rule was followed completely: 24 leftover repro files went to 0.
- But no-source-edit failures stayed at 16. The repro script was a symptom: those runs write the repro (now in /tmp) and still never edit source.
  The next lever is forcing an edit earlier, for example the 0.24 notebook's "edit by call 12" rule.
- 19 of the 61 tasks are solved by at least one of the three variants, so run-to-run variance is large.
