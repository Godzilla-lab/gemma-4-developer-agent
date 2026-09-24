# fastapi / starlette / pydantic

## Layout
- `fastapi/routing.py`: `APIRoute`, `APIRouter`, request handling (`get_request_handler`), response serialization (`serialize_response`, `_prepare_response_content`).
- `fastapi/dependencies/utils.py`: parameter and dependency analysis (`get_dependant`, `solve_dependencies`, `request_params_to_args`, `request_body_to_args`). Most "parameter not parsed / wrong validation error" bugs live here.
- `fastapi/params.py` and `fastapi/param_functions.py`: `Query`, `Path`, `Body`, `Header`, `Cookie`, `Form`, `File`, `Depends`. A new keyword argument usually has to be added in BOTH files, in every class and function, in the same position.
- `fastapi/openapi/utils.py` and `fastapi/openapi/models.py`: OpenAPI schema generation.
- `fastapi/_compat.py`: the pydantic v1 / v2 compatibility layer. Check `PYDANTIC_V2` branches and fix both sides when the bug is not version-specific.
- `fastapi/encoders.py`: `jsonable_encoder`.
- `fastapi/applications.py`: the `FastAPI` class. Its route decorators mirror `APIRouter`; keep them in sync.

## Tips
- Tests use `fastapi.testclient.TestClient`. A quick repro: build a tiny app in /tmp, call it with `TestClient(app)`, and print `response.status_code` and `response.json()`.
- OpenAPI tests compare the full schema dict, so changes to schema output must be exact.
- Starlette is an installed dependency, not part of the repo. Do not edit site-packages; work around starlette behavior inside fastapi.
