# Failure analysis: top15-t6-think on fastapi (67) + httpx (1), Kaggle 4xL4, 2026-10-14

## Findings
- 10/68 resolved locally.
- **TIMEOUT_NOEDIT, 21 of 58 failures:** no source edit, and the analyzer sub-agent used a median **311 s of the 360 s budget**. All 21 had read the gold file.
- WRONG_FILE, 16: 14 of these never edited source; only scratch files changed. The analyzer took a median 177 s.
- BROKE_IMPORT, 13 (exit 2): probably the known local-verifier problem. Gold patches fail locally on most fastapi tasks (starlette/wheels, forum 743973), so these are not counted against the agent.
- Combined with rich+requests: **62 of 106 failures (58%) never edited a source file, and the analyzer ate most of the clock in those runs.** That is the biggest bucket by far.


| label | fastapi | httpx | total |
|---|---|---|---|
| TIMEOUT_NOEDIT | 21 | 0 | 21 |
| WRONG_FILE | 16 | 0 | 16 |
| BROKE_IMPORT | 12 | 1 | 13 |
| PASS | 10 | 0 | 10 |
| WRONG_FIX | 6 | 0 | 6 |
| EDIT_LOOP | 2 | 0 | 2 |

Failures: 58/68. Of these, the agent read or grepped a gold file in 56 (96%): "found it, did not fix it" vs "never found it".

| id | label | read gold | edited | gold | calls | max repeat | s | exit |
|---|---|---|---|---|---|---|---|---|
| fastapi_13713 | BROKE_IMPORT | y | fastapi/applications.py, fastapi/openapi/utils.py | fastapi/applications.py, fastapi/openapi/utils.py | 73 | 5 | 298 | 2 |
| fastapi_13786 | BROKE_IMPORT | y | fastapi/security/api_key.py, repro.py | docs_src/authentication_error_status_code/tutorial001_an.py, docs_src/authentication_error_status_code/tutorial001_an_py39.py, docs_src/security/tutorial003.py, docs_src/security/tutorial003_an.py | 21 | 3 | 370 | 2 |
| fastapi_14186 | BROKE_IMPORT | y | fastapi/_compat/v1.py, repro.py | fastapi/_compat/__init__.py, fastapi/_compat/main.py, fastapi/_compat/may_v1.py, fastapi/_compat/shared.py | 23 | 1 | 338 | 2 |
| fastapi_14297 | BROKE_IMPORT | y | fastapi/_compat/v2.py, repro.py | fastapi/_compat/v2.py | 21 | 2 | 222 | 2 |
| fastapi_14303 | BROKE_IMPORT | y | fastapi/dependencies/utils.py | fastapi/dependencies/utils.py | 20 | 2 | 172 | 2 |
| fastapi_14361 | BROKE_IMPORT | y | fastapi/_compat/v2.py | fastapi/_compat/v2.py | 18 | 1 | 375 | 2 |
| fastapi_14605 | BROKE_IMPORT | y | fastapi/dependencies/utils.py, fastapi/exceptions.py, fastapi/openapi/utils.py, fastapi/params.py | fastapi/dependencies/utils.py, fastapi/exceptions.py, fastapi/openapi/utils.py, fastapi/params.py | 50 | 2 | 225 | 2 |
| fastapi_14791 | BROKE_IMPORT | y | fastapi/openapi/utils.py | fastapi/openapi/utils.py | 58 | 31 | 371 | 2 |
| fastapi_14953 | BROKE_IMPORT | y | fastapi/datastructures.py, fastapi/openapi/utils.py, repro.py | docs_src/json_base64_bytes/tutorial001_py310.py, fastapi/_compat/v2.py, fastapi/datastructures.py, scripts/playwright/json_base64_bytes/image01.py | 46 | 6 | 372 | 2 |
| fastapi_14964 | BROKE_IMPORT | y | fastapi/responses.py | fastapi/responses.py | 38 | 3 | 325 | 2 |
| fastapi_15030 | BROKE_IMPORT | y | fastapi/responses.py | docs_src/server_sent_events/tutorial001_py310.py, docs_src/server_sent_events/tutorial002_py310.py, docs_src/server_sent_events/tutorial003_py310.py, docs_src/server_sent_events/tutorial004_py310.py | 21 | 5 | 352 | 2 |
| fastapi_15661 | BROKE_IMPORT | y | scripts/prepare_release.py | scripts/prepare_release.py | 25 | 2 | 328 | 2 |
| httpx_3672 | BROKE_IMPORT | y | src/httpx/_parsers.py | src/ahttpx/_parsers.py, src/ahttpx/_pool.py, src/ahttpx/_server.py, src/httpx/_network.py | 18 | 1 | 363 | 2 |
| fastapi_15588 | EDIT_LOOP | y | fastapi/sse.py | fastapi/sse.py | 20 | 2 | 232 | 1 |
| fastapi_15763 | EDIT_LOOP | y | fastapi/routing.py | fastapi/routing.py | 50 | 3 | 372 | 1 |
| fastapi_14077 | PASS | y | fastapi/exception_handlers.py, fastapi/openapi/utils.py | docs_src/handling_errors/tutorial005.py, fastapi/exception_handlers.py, fastapi/openapi/utils.py | 19 | 1 | 122 | 0 |
| fastapi_14301 | PASS | y | fastapi/dependencies/utils.py, repro.py | fastapi/dependencies/utils.py | 37 | 6 | 373 | 0 |
| fastapi_14372 | PASS | y | fastapi/dependencies/utils.py, fastapi/params.py | fastapi/dependencies/utils.py, fastapi/params.py | 101 | 73 | 375 | 0 |
| fastapi_14463 | PASS | y | fastapi/openapi/utils.py | fastapi/openapi/utils.py | 18 | 3 | 130 | 0 |
| fastapi_14492 | PASS | y | docs_src/metadata/tutorial001_1_py39.py | docs_src/metadata/tutorial001_1_py39.py | 14 | 2 | 67 | 0 |
| fastapi_14786 | PASS | y | fastapi/security/utils.py | fastapi/security/utils.py | 13 | 2 | 87 | 0 |
| fastapi_14851 | PASS | y | repro.py | fastapi/routing.py | 64 | 2 | 375 | 0 |
| fastapi_14873 | PASS | y | fastapi/routing.py | fastapi/routing.py | 28 | 4 | 191 | 0 |
| fastapi_15589 | PASS | y | fastapi/dependencies/utils.py, repro.py | fastapi/dependencies/utils.py | 15 | 3 | 370 | 0 |
| fastapi_9555 | PASS | y | fastapi/dependencies/models.py | fastapi/dependencies/models.py | 110 | 86 | 373 | 0 |
| fastapi_11355 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/utils.py | 19 | 1 | 369 | -1 |
| fastapi_13537 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/utils.py | 7 | 1 | 365 | -1 |
| fastapi_13920 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/utils.py | 13 | 2 | 373 | -1 |
| fastapi_14099 | TIMEOUT_NOEDIT | y |  | docs_src/dependencies/tutorial013_an_py310.py, docs_src/dependencies/tutorial014_an_py310.py, fastapi/applications.py, fastapi/middleware/asyncexitstack.py | 39 | 2 | 370 | -1 |
| fastapi_14262 | TIMEOUT_NOEDIT | y |  | docs_src/dependencies/tutorial008e.py, docs_src/dependencies/tutorial008e_an.py, docs_src/dependencies/tutorial008e_an_py39.py, fastapi/dependencies/models.py | 24 | 1 | 367 | -1 |
| fastapi_14306 | TIMEOUT_NOEDIT | y |  | fastapi/exceptions.py, fastapi/routing.py | 22 | 1 | 368 | -1 |
| fastapi_14371 | TIMEOUT_NOEDIT | y |  | fastapi/_compat/v2.py, fastapi/dependencies/utils.py, fastapi/openapi/utils.py, fastapi/params.py | 98 | 75 | 367 | -1 |
| fastapi_14419 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/models.py, fastapi/dependencies/utils.py | 12 | 1 | 367 | -1 |
| fastapi_14448 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/models.py, fastapi/dependencies/utils.py | 20 | 2 | 371 | -1 |
| fastapi_14482 | TIMEOUT_NOEDIT | y |  | fastapi/_compat/v2.py | 17 | 1 | 370 | -1 |
| fastapi_14485 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/utils.py | 20 | 2 | 370 | -1 |
| fastapi_14512 | TIMEOUT_NOEDIT | y |  | fastapi/_compat/v2.py | 27 | 1 | 370 | -1 |
| fastapi_14609 | TIMEOUT_NOEDIT | y |  | docs_src/request_form_models/tutorial002_pv1_an_py39.py, docs_src/request_form_models/tutorial002_pv1_py39.py, fastapi/_compat/__init__.py, fastapi/_compat/main.py | 34 | 3 | 373 | -1 |
| fastapi_14962 | TIMEOUT_NOEDIT | y |  | docs_src/custom_response/tutorial010_py310.py, fastapi/_compat/v2.py, fastapi/routing.py | 25 | 1 | 367 | -1 |
| fastapi_14978 | TIMEOUT_NOEDIT | y |  | docs_src/strict_content_type/tutorial001_py310.py, fastapi/applications.py, fastapi/routing.py | 23 | 2 | 376 | -1 |
| fastapi_14986 | TIMEOUT_NOEDIT | y |  | fastapi/applications.py, fastapi/openapi/docs.py | 14 | 1 | 375 | -1 |
| fastapi_15745 | TIMEOUT_NOEDIT | y |  | docs_src/path_operation_advanced_configuration/tutorial002_py310.py, fastapi/applications.py, fastapi/openapi/utils.py, fastapi/routing.py | 20 | 1 | 367 | -1 |
| fastapi_15785 | TIMEOUT_NOEDIT | y |  | fastapi/openapi/utils.py, fastapi/routing.py | 178 | 81 | 370 | -1 |
| fastapi_5624 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/utils.py | 17 | 1 | 370 | -1 |
| fastapi_9425 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/utils.py | 19 | 1 | 366 | -1 |
| fastapi_9753 | TIMEOUT_NOEDIT | y |  | fastapi/dependencies/models.py | 16 | 1 | 366 | -1 |
| fastapi_11194 | WRONG_FILE | y | repro.py | fastapi/dependencies/utils.py | 48 | 3 | 368 | 1 |
| fastapi_12942 | WRONG_FILE | y | /tmp/repro.py | fastapi/_compat.py | 16 | 2 | 371 | -1 |
| fastapi_13207 | WRONG_FILE | y | repro.py | fastapi/_compat/v2.py | 51 | 10 | 374 | 2 |
| fastapi_14246 | WRONG_FILE | y | /tmp/repro.py | fastapi/_compat/v2.py | 98 | 3 | 368 | -1 |
| fastapi_14266 | WRONG_FILE | n | repro.py, repro_no_routes.py | fastapi/dependencies/utils.py | 52 | 14 | 373 | 2 |
| fastapi_14349 | WRONG_FILE | y | reproduce_ref.py | fastapi/_compat/v2.py | 10 | 1 | 373 | 2 |
| fastapi_14356 | WRONG_FILE | y | repro.py | fastapi/dependencies/utils.py | 21 | 2 | 374 | 2 |
| fastapi_14360 | WRONG_FILE | y | /tmp/repro.py | fastapi/dependencies/utils.py | 12 | 1 | 370 | -1 |
| fastapi_14430 | WRONG_FILE | y | reproduce_issue.py | fastapi/_compat/v2.py | 31 | 8 | 375 | 2 |
| fastapi_14455 | WRONG_FILE | y | reproduce_issue.py | fastapi/openapi/utils.py | 19 | 1 | 373 | 2 |
| fastapi_14458 | WRONG_FILE | y | /tmp/repro.py | fastapi/dependencies/models.py | 9 | 1 | 368 | -1 |
| fastapi_14459 | WRONG_FILE | y | /tmp/repro.py | fastapi/dependencies/models.py, fastapi/dependencies/utils.py, fastapi/openapi/utils.py | 41 | 4 | 368 | -1 |
| fastapi_14583 | WRONG_FILE | y | fastapi/temp_pydantic_v1_params.py | fastapi/dependencies/utils.py, fastapi/routing.py | 19 | 2 | 370 | 2 |
| fastapi_14616 | WRONG_FILE | y | reproduce_fastapi.py, reproduce_issue.py | fastapi/dependencies/utils.py | 49 | 7 | 369 | 1 |
| fastapi_15023 | WRONG_FILE | n | docs/en/docs/tutorial/stream-json-lines.md, docs_src/stream_json_lines/tutorial001_py310.py | docs_src/stream_data/tutorial002_py310.py | 35 | 2 | 371 | 2 |
| fastapi_5077 | WRONG_FILE | y | repro.py | fastapi/dependencies/utils.py | 16 | 2 | 373 | 1 |
| fastapi_14258 | WRONG_FIX | y | fastapi/routing.py | fastapi/routing.py | 47 | 2 | 285 | 1 |
| fastapi_14479 | WRONG_FIX | y | fastapi/dependencies/utils.py | fastapi/dependencies/utils.py | 185 | 162 | 327 | 1 |
| fastapi_14487 | WRONG_FIX | y | docs_src/custom_request_and_route/tutorial002.py, docs_src/custom_request_and_route/tutorial002_an.py, docs_src/custom_request_and_route/tutorial002_an_py310.py, docs_src/custom_request_and_route/tutorial002_an_py39.py | docs_src/handling_errors/tutorial004.py | 34 | 1 | 372 | 1 |
| fastapi_14794 | WRONG_FIX | y | fastapi/dependencies/utils.py | fastapi/dependencies/utils.py | 24 | 3 | 207 | 1 |
| fastapi_15280 | WRONG_FIX | y | fastapi/applications.py, fastapi/routing.py | docs_src/vibe/tutorial001_py310.py, fastapi/applications.py | 57 | 3 | 366 | 1 |
| fastapi_15800 | WRONG_FIX | y | fastapi/applications.py, fastapi/routing.py | docs_src/frontend/tutorial001_py310.py, docs_src/frontend/tutorial002_py310.py, docs_src/frontend/tutorial003_py310.py, docs_src/frontend/tutorial004_py310.py | 38 | 4 | 293 | 1 |
