# fastapi / starlette / pydantic

In the 67 public fastapi tasks, the most-changed files were `fastapi/dependencies/utils.py` (27), `fastapi/routing.py` (16), `fastapi/_compat/v2.py` (13), `fastapi/openapi/utils.py` (12), `fastapi/applications.py` (7) and `fastapi/dependencies/models.py` (7).

## Layout
- `fastapi/dependencies/utils.py`: parameter and dependency analysis (`get_dependant`, `solve_dependencies`, `request_params_to_args`, `request_body_to_args`). Most "parameter not parsed / wrong validation error / dependency behaves wrong" changes live here.
- `fastapi/dependencies/models.py`: the `Dependant` model that stores the analyzed parameters.
- `fastapi/routing.py`: `APIRoute`, `APIRouter`, request handling (`get_request_handler`), response serialization (`serialize_response`), streaming responses.
- `fastapi/_compat/`: a package (not a single module) with the pydantic compatibility layer. `v2.py` holds the pydantic v2 code; check the package `__init__.py` for what is re-exported.
- `fastapi/openapi/utils.py` and `fastapi/openapi/models.py`: OpenAPI and JSON Schema generation.
- `fastapi/params.py` and `fastapi/param_functions.py`: `Query`, `Path`, `Body`, `Header`, `Cookie`, `Form`, `File`, `Depends`, `Security`. A new keyword argument usually has to be added in BOTH files, in every class and function, in the same position.
- `fastapi/applications.py`: the `FastAPI` class. Its route decorators (`get`, `post`, `api_route`, `websocket`, ...) mirror `APIRouter`; keep both in sync when adding a parameter.
- `fastapi/encoders.py`: `jsonable_encoder`. `fastapi/exceptions.py`: exception classes.
- `fastapi/security/`: security schemes (`OAuth2PasswordBearer`, `HTTPBearer`, `APIKeyHeader`, ...).

## Docs examples are code
`docs_src/` holds runnable example apps, and tests under `tests/test_tutorial/` import them. When a task changes an API or behavior that an example demonstrates, update the example too. 15 of the 67 public fastapi fixes changed `docs_src/`.

## Tips
- Tests use `fastapi.testclient.TestClient`. A quick repro: build a tiny app in /tmp, call it with `TestClient(app)`, and print `response.status_code` and `response.json()`.
- OpenAPI tests compare the full schema dict, so schema output changes must be exact.
- Starlette and pydantic are installed dependencies, not part of the repo. Never edit site-packages; handle their behavior inside fastapi.
- Titles start with gitmoji: a sparkles emoji means a feature, a bug emoji a fix, a recycling emoji a refactor, a memo emoji docs, an up-arrow emoji a dependency upgrade.
