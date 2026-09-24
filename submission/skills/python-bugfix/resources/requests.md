# requests (psf/requests) and urllib3

## Layout
- `requests/models.py` (or `src/requests/models.py`): `Request`, `PreparedRequest` (`prepare_url`, `prepare_headers`, `prepare_body`, `prepare_auth`, `prepare_content_length`), `Response` (`iter_content`, `text`, `json`, `raise_for_status`).
- `requests/sessions.py`: `Session`, `merge_setting`, redirect handling in `SessionRedirectMixin` (`resolve_redirects`, `rebuild_auth`, `rebuild_proxies`, `rebuild_method`).
- `requests/adapters.py`: `HTTPAdapter`, connection pooling, proxy and TLS handling, translation of urllib3 exceptions into requests exceptions.
- `requests/utils.py`: helpers such as `get_encoding_from_headers`, `requote_uri`, `should_bypass_proxies`, `get_environ_proxies`, `super_len`, `to_key_val_list`.
- `requests/auth.py`, `requests/cookies.py`, `requests/structures.py` (`CaseInsensitiveDict`), `requests/exceptions.py`.

## Tips
- The sandbox is offline, so real HTTP calls fail. Test by preparing requests (`requests.Request(...).prepare()`), calling helpers directly, or using the local test server fixtures the test suite already has (`httpbin` fixtures need network; prefer unit-level checks).
- Exceptions subclass both requests and standard exceptions in places (for example `JSONDecodeError`). Keep inheritance intact.
- urllib3 is an installed dependency. Do not edit site-packages.
