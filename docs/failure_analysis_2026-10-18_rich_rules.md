# Failure analysis

| label | requests | rich | total |
|---|---|---|---|
| WRONG_FIX | 8 | 10 | 18 |
| PASS | 1 | 15 | 16 |
| WRONG_FILE | 2 | 14 | 16 |
| EDIT_LOOP | 2 | 4 | 6 |
| TIMEOUT_NOEDIT | 0 | 3 | 3 |
| BROKE_IMPORT | 0 | 1 | 1 |
| VERIFY_HUNG | 0 | 1 | 1 |

Failures: 45/61. Of these, the agent read or grepped a gold file in 40 (88%): "found it, did not fix it" vs "never found it".

| id | label | read gold | edited | gold | calls | max repeat | s | exit |
|---|---|---|---|---|---|---|---|---|
| rich_3930 | BROKE_IMPORT | y | rich/cells.py | rich/__main__.py, rich/_cell_widths.py, rich/_unicode_data/__init__.py, rich/_unicode_data/_versions.py | 35 | 3 | 365 | 2 |
| requests_6592 | EDIT_LOOP | y | src/requests/status_codes.py | src/requests/status_codes.py | 29 | 8 | 212 | 1 |
| requests_7427 | EDIT_LOOP | y | src/requests/utils.py | src/requests/utils.py | 38 | 3 | 364 | 1 |
| rich_3064 | EDIT_LOOP | y | /tmp/repro.py, rich/markdown.py | rich/markdown.py | 68 | 16 | 362 | -1 |
| rich_3486 | EDIT_LOOP | y | rich/traceback.py | rich/default_styles.py, rich/syntax.py, rich/traceback.py | 54 | 6 | 366 | 1 |
| rich_3676 | EDIT_LOOP | y | /tmp/repro.py, rich/traceback.py | rich/default_styles.py, rich/traceback.py | 46 | 27 | 362 | -1 |
| rich_4070 | EDIT_LOOP | y | rich/logging.py | rich/_emoji_replace.py, rich/console.py, rich/emoji.py, rich/logging.py | 55 | 10 | 368 | 1 |
| requests_6644 | PASS | y | src/requests/models.py | src/requests/adapters.py | 40 | 2 | 262 | 0 |
| rich_2725 | PASS | y | rich/table.py | rich/table.py | 17 | 3 | 194 | 0 |
| rich_2943 | PASS | y | rich/style.py | rich/style.py | 40 | 3 | 163 | 0 |
| rich_3006 | PASS | y | rich/repr.py | rich/repr.py | 31 | 5 | 176 | 0 |
| rich_3043 | PASS | y | rich/_export_format.py | rich/_export_format.py | 16 | 3 | 119 | 0 |
| rich_3067 | PASS | y | rich/highlighter.py | rich/highlighter.py | 150 | 108 | 364 | 0 |
| rich_3278 | PASS | y | rich/ansi.py | rich/ansi.py | 51 | 4 | 365 | 0 |
| rich_3454 | PASS | y | rich/highlighter.py | rich/highlighter.py | 41 | 18 | 352 | 0 |
| rich_3470 | PASS | y | rich/console.py | rich/console.py | 47 | 2 | 366 | 0 |
| rich_3518 | PASS | y | rich/table.py | rich/table.py | 24 | 2 | 108 | 0 |
| rich_3718 | PASS | y | rich/panel.py | rich/panel.py | 16 | 2 | 121 | 0 |
| rich_3777 | PASS | y | rich/console.py | rich/console.py, rich/diagnose.py | 53 | 2 | 365 | 0 |
| rich_3894 | PASS | y | rich/_inspect.py | rich/_inspect.py | 17 | 3 | 117 | 0 |
| rich_3905 | PASS | y | rich/progress.py | rich/progress.py | 157 | 136 | 348 | 0 |
| rich_4075 | PASS | y | rich/console.py | rich/console.py | 51 | 5 | 366 | 0 |
| rich_4077 | PASS | y | rich/file_proxy.py | rich/file_proxy.py | 24 | 2 | 221 | 0 |
| rich_3521 | TIMEOUT_NOEDIT | y |  | rich/segment.py | 31 | 3 | 362 | -1 |
| rich_3942 | TIMEOUT_NOEDIT | y |  | rich/default_styles.py, rich/markdown.py | 37 | 7 | 362 | -1 |
| rich_4006 | TIMEOUT_NOEDIT | y |  | rich/cells.py | 5 | 1 | 362 | -1 |
| rich_3772 | VERIFY_HUNG | y | rich/traceback.py | rich/traceback.py | 29 | 6 | 663 | 124 |
| requests_6757 | WRONG_FILE | n | src/requests/__init__.py | src/requests/compat.py, src/requests/utils.py | 58 | 10 | 436 | 1 |
| requests_7433 | WRONG_FILE | y | /tmp/check_iterable.py, /tmp/repro.py | src/requests/models.py | 36 | 3 | 361 | -1 |
| rich_3063 | WRONG_FILE | y | /tmp/repro.py | rich/markup.py | 30 | 2 | 362 | -1 |
| rich_3105 | WRONG_FILE | n | /tmp/repro.py | rich/_export_format.py | 50 | 3 | 362 | -1 |
| rich_3130 | WRONG_FILE | y | /tmp/repro.py | rich/markdown.py | 56 | 2 | 362 | -1 |
| rich_3180 | WRONG_FILE | y | /tmp/repro.py | rich/_wrap.py, rich/cells.py | 35 | 2 | 362 | -1 |
| rich_3469 | WRONG_FILE | y | rich/rule.py | rich/markdown.py | 41 | 3 | 365 | 1 |
| rich_3472 | WRONG_FILE | y | /tmp/repro.py | rich/pretty.py | 75 | 2 | 363 | -1 |
| rich_3480 | WRONG_FILE | y | /tmp/repro.py | rich/text.py | 10 | 2 | 362 | -1 |
| rich_3506 | WRONG_FILE | y | /tmp/repro.py, /tmp/repro_control.py | rich/segment.py | 33 | 4 | 362 | -1 |
| rich_3882 | WRONG_FILE | y | /tmp/repro.py | rich/prompt.py | 12 | 1 | 363 | -1 |
| rich_3935 | WRONG_FILE | n | /tmp/repro.py | rich/table.py | 36 | 2 | 362 | -1 |
| rich_3938 | WRONG_FILE | y | /tmp/repro.py | rich/console.py, rich/segment.py | 48 | 2 | 362 | -1 |
| rich_3944 | WRONG_FILE | n | rich/_export_format.py | rich/cells.py | 38 | 2 | 365 | 1 |
| rich_4076 | WRONG_FILE | n | rich/pretty.py | rich/ansi.py | 40 | 2 | 366 | 1 |
| rich_4079 | WRONG_FILE | y | /tmp/repro.py | rich/markdown.py | 38 | 2 | 363 | -1 |
| requests_6589 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 26 | 3 | 225 | 1 |
| requests_6629 | WRONG_FIX | y | src/requests/exceptions.py | src/requests/exceptions.py | 27 | 2 | 401 | 1 |
| requests_7205 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 24 | 2 | 193 | 1 |
| requests_7309 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 18 | 2 | 138 | 1 |
| requests_7315 | WRONG_FIX | y | src/requests/adapters.py | src/requests/adapters.py | 132 | 86 | 363 | 1 |
| requests_7328 | WRONG_FIX | y | src/requests/sessions.py | src/requests/sessions.py | 26 | 1 | 337 | 1 |
| requests_7502 | WRONG_FIX | y | src/requests/models.py | src/requests/models.py | 42 | 2 | 436 | 1 |
| requests_7505 | WRONG_FIX | y | src/requests/_types.py, src/requests/models.py, src/requests/utils.py | src/requests/_types.py, src/requests/models.py | 49 | 2 | 436 | 1 |
| rich_3052 | WRONG_FIX | y | rich/prompt.py | rich/prompt.py | 26 | 2 | 176 | 1 |
| rich_3061 | WRONG_FIX | y | rich/text.py | rich/text.py | 52 | 5 | 365 | 1 |
| rich_3296 | WRONG_FIX | y | rich/syntax.py | rich/syntax.py | 22 | 2 | 163 | 1 |
| rich_3468 | WRONG_FIX | y | rich/console.py | rich/console.py | 48 | 2 | 365 | 1 |
| rich_3471 | WRONG_FIX | y | rich/text.py | rich/text.py | 34 | 5 | 287 | 1 |
| rich_3535 | WRONG_FIX | y | rich/cells.py | rich/cells.py, rich/segment.py | 111 | 71 | 365 | 1 |
| rich_3675 | WRONG_FIX | y | rich/console.py | rich/console.py, rich/diagnose.py | 34 | 2 | 165 | 1 |
| rich_3782 | WRONG_FIX | y | rich/syntax.py | rich/syntax.py | 44 | 2 | 366 | 1 |
| rich_3934 | WRONG_FIX | y | rich/live_render.py | rich/live.py, rich/live_render.py | 31 | 3 | 282 | 1 |
| rich_3953 | WRONG_FIX | y | rich/cells.py | rich/cells.py | 36 | 2 | 365 | 1 |
