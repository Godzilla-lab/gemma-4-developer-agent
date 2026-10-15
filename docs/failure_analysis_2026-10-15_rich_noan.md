# Failure analysis

| label | requests | rich | total |
|---|---|---|---|
| WRONG_FIX | 8 | 13 | 21 |
| WRONG_FILE | 3 | 13 | 16 |
| PASS | 1 | 13 | 14 |
| EDIT_LOOP | 1 | 4 | 5 |
| TIMEOUT_NOEDIT | 0 | 3 | 3 |
| VERIFY_HUNG | 0 | 2 | 2 |

Failures: 47/61. Of these, the agent read or grepped a gold file in 41 (87%): "found it, did not fix it" vs "never found it".

| id | label | read gold | edited | gold | calls | max repeat | s | exit |
|---|---|---|---|---|---|---|---|---|
| requests_7433 | EDIT_LOOP | y | repro.py, repro_debug.py, src/requests/models.py | src/requests/models.py | 38 | 2 | 436 | 1 |
| rich_3278 | EDIT_LOOP | y | rich/ansi.py | rich/ansi.py | 30 | 8 | 264 | 1 |
| rich_3535 | EDIT_LOOP | y | rich/cells.py | rich/cells.py, rich/segment.py | 137 | 87 | 365 | 1 |
| rich_3953 | EDIT_LOOP | y | repro.py, rich/cells.py | rich/cells.py | 32 | 3 | 365 | 1 |
| rich_4070 | EDIT_LOOP | y | rich/logging.py | rich/_emoji_replace.py, rich/console.py, rich/emoji.py, rich/logging.py | 49 | 11 | 368 | 1 |
| requests_6644 | PASS | y | src/requests/models.py | src/requests/adapters.py | 171 | 132 | 363 | 0 |
| rich_2725 | PASS | y | rich/table.py | rich/table.py | 24 | 3 | 162 | 0 |
| rich_2943 | PASS | y | rich/style.py | rich/style.py | 20 | 2 | 93 | 0 |
| rich_3006 | PASS | y | rich/repr.py | rich/repr.py | 29 | 3 | 135 | 0 |
| rich_3043 | PASS | y | rich/_export_format.py | rich/_export_format.py | 15 | 3 | 114 | 0 |
| rich_3067 | PASS | y | repro.py, rich/highlighter.py | rich/highlighter.py | 33 | 4 | 184 | 0 |
| rich_3454 | PASS | y | rich/highlighter.py | rich/highlighter.py | 108 | 59 | 365 | 0 |
| rich_3472 | PASS | y | repro.py, rich/pretty.py | rich/pretty.py | 58 | 4 | 366 | 0 |
| rich_3518 | PASS | y | repro.py, rich/table.py | rich/table.py | 78 | 7 | 365 | 0 |
| rich_3718 | PASS | y | rich/panel.py | rich/panel.py | 19 | 3 | 163 | 0 |
| rich_3882 | PASS | y | rich/prompt.py | rich/prompt.py | 19 | 3 | 93 | 0 |
| rich_3894 | PASS | y | rich/_inspect.py | rich/_inspect.py | 12 | 2 | 102 | 0 |
| rich_3905 | PASS | y | rich/progress.py | rich/progress.py | 17 | 1 | 101 | 0 |
| rich_4079 | PASS | y | rich/markdown.py | rich/markdown.py | 57 | 2 | 326 | 0 |
| rich_3105 | TIMEOUT_NOEDIT | n |  | rich/_export_format.py | 35 | 4 | 362 | -1 |
| rich_3506 | TIMEOUT_NOEDIT | y |  | rich/segment.py | 19 | 1 | 362 | -1 |
| rich_3521 | TIMEOUT_NOEDIT | y |  | rich/segment.py | 16 | 2 | 362 | -1 |
| rich_3480 | VERIFY_HUNG | y | repro.py | rich/text.py | 13 | 2 | 665 | 124 |
| rich_3772 | VERIFY_HUNG | y | repro.py | rich/traceback.py | 39 | 2 | 664 | 124 |
| requests_6757 | WRONG_FILE | n | tox.ini | src/requests/compat.py, src/requests/utils.py | 18 | 4 | 361 | -1 |
| requests_7328 | WRONG_FILE | y | repro.py | src/requests/sessions.py | 35 | 2 | 436 | 1 |
| requests_7502 | WRONG_FILE | y | repro.py, repro_full.py | src/requests/models.py | 52 | 5 | 436 | 1 |
| rich_3063 | WRONG_FILE | y | repro.py | rich/markup.py | 26 | 3 | 365 | 1 |
| rich_3064 | WRONG_FILE | y | repro.py | rich/markdown.py | 61 | 31 | 366 | 1 |
| rich_3468 | WRONG_FILE | y | /tmp/repro.py | rich/console.py | 37 | 2 | 363 | -1 |
| rich_3469 | WRONG_FILE | n | repro.py | rich/markdown.py | 32 | 3 | 365 | 1 |
| rich_3471 | WRONG_FILE | y | /tmp/repro.py | rich/text.py | 21 | 3 | 362 | -1 |
| rich_3782 | WRONG_FILE | y | repro.py, repro_segments.py | rich/syntax.py | 26 | 4 | 365 | 1 |
| rich_3930 | WRONG_FILE | y | repro.py | rich/__main__.py, rich/_cell_widths.py, rich/_unicode_data/__init__.py, rich/_unicode_data/_versions.py | 26 | 2 | 366 | 2 |
| rich_3934 | WRONG_FILE | y | /tmp/repro.py | rich/live.py, rich/live_render.py | 26 | 2 | 364 | -1 |
| rich_3935 | WRONG_FILE | n | repro.py, tmp/repro.py | rich/table.py | 56 | 6 | 366 | 1 |
| rich_3938 | WRONG_FILE | y | repro.py | rich/console.py, rich/segment.py | 45 | 3 | 366 | 1 |
| rich_3944 | WRONG_FILE | n | rich/_export_format.py, rich/console.py | rich/cells.py | 46 | 9 | 365 | 1 |
| rich_4075 | WRONG_FILE | y | /tmp/repro.py | rich/console.py | 67 | 3 | 363 | -1 |
| rich_4076 | WRONG_FILE | n | repro.py, repro_inline.py, repro_syntax.py, rich/markdown.py | rich/ansi.py | 40 | 3 | 365 | 1 |
| requests_6589 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 29 | 2 | 250 | 1 |
| requests_6592 | WRONG_FIX | y | src/requests/status_codes.py | src/requests/status_codes.py | 31 | 2 | 203 | 1 |
| requests_6629 | WRONG_FIX | y | src/requests/exceptions.py | src/requests/exceptions.py | 49 | 3 | 361 | -1 |
| requests_7205 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 23 | 2 | 189 | 1 |
| requests_7309 | WRONG_FIX | y | src/requests/utils.py | src/requests/utils.py | 14 | 2 | 129 | 1 |
| requests_7315 | WRONG_FIX | y | repro.py, src/requests/adapters.py | src/requests/adapters.py | 27 | 2 | 176 | 1 |
| requests_7427 | WRONG_FIX | y | repro.py, src/requests/utils.py | src/requests/utils.py | 28 | 3 | 364 | 1 |
| requests_7505 | WRONG_FIX | y | src/requests/_types.py, src/requests/models.py, src/requests/utils.py | src/requests/_types.py, src/requests/models.py | 38 | 2 | 399 | 1 |
| rich_3052 | WRONG_FIX | y | rich/prompt.py | rich/prompt.py | 19 | 2 | 190 | 1 |
| rich_3061 | WRONG_FIX | y | repro.py, rich/text.py | rich/text.py | 43 | 3 | 365 | 1 |
| rich_3130 | WRONG_FIX | y | rich/markdown.py | rich/markdown.py | 39 | 3 | 366 | 1 |
| rich_3180 | WRONG_FIX | y | rich/_wrap.py | rich/_wrap.py, rich/cells.py | 20 | 2 | 367 | 1 |
| rich_3296 | WRONG_FIX | y | repro.py, repro_2.py, repro_3.py, repro_4.py | rich/syntax.py | 46 | 6 | 365 | 1 |
| rich_3470 | WRONG_FIX | y | repro.py, rich/console.py | rich/console.py | 45 | 4 | 366 | 1 |
| rich_3486 | WRONG_FIX | y | repro.py, rich/traceback.py | rich/default_styles.py, rich/syntax.py, rich/traceback.py | 33 | 4 | 366 | 1 |
| rich_3675 | WRONG_FIX | y | rich/console.py | rich/console.py, rich/diagnose.py | 19 | 1 | 108 | 1 |
| rich_3676 | WRONG_FIX | y | rich/default_styles.py, rich/traceback.py | rich/default_styles.py, rich/traceback.py | 104 | 51 | 366 | 1 |
| rich_3777 | WRONG_FIX | y | rich/console.py | rich/console.py, rich/diagnose.py | 48 | 2 | 369 | 1 |
| rich_3942 | WRONG_FIX | y | repro.py, rich/default_styles.py | rich/default_styles.py, rich/markdown.py | 27 | 2 | 366 | 1 |
| rich_4006 | WRONG_FIX | y | rich/cells.py | rich/cells.py | 68 | 44 | 365 | 1 |
| rich_4077 | WRONG_FIX | y | rich/file_proxy.py | rich/file_proxy.py | 27 | 2 | 160 | 1 |
