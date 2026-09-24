---
name: python-bugfix
description: Repository-specific notes for fixing issues in fastapi/starlette/pydantic, rich, requests/urllib3 and httpx/httpcore style Python codebases. Load the resource that matches the repository you are working on.
---

# Python bug-fix notes

Load the resource for the current repository with `load_skill_resource`:

| Repository | Resource |
| --- | --- |
| fastapi/fastapi (also starlette, pydantic) | `resources/fastapi.md` |
| Textualize/rich | `resources/rich.md` |
| psf/requests (also urllib3) | `resources/requests.md` |
| encode/httpx (also httpcore) | `resources/httpx.md` |
| anything else | `resources/general.md` |

The hidden test set comes from different, private repositories built the same way, so `resources/general.md` applies everywhere.
