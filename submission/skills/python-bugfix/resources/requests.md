# requests (psf/requests)

The package lives under `src/requests/`. The 13 public requests fixes were small (median 4 changed lines), mostly in `src/requests/utils.py` (5), `src/requests/models.py` (3) and `src/requests/adapters.py` (2).

## Layout
- `src/requests/utils.py`: helpers such as `get_encoding_from_headers`, `requote_uri`, `should_bypass_proxies`, `get_environ_proxies`, `super_len`, `to_key_val_list`, `parse_header_links`.
- `src/requests/models.py`: `Request`, `PreparedRequest` (`prepare_url`, `prepare_headers`, `prepare_body`, `prepare_auth`, `prepare_content_length`), `Response` (`iter_content`, `text`, `json`, `raise_for_status`).
- `src/requests/sessions.py`: `Session`, `merge_setting`, redirect handling (`resolve_redirects`, `rebuild_auth`, `rebuild_proxies`, `rebuild_method`).
- `src/requests/adapters.py`: `HTTPAdapter`, connection pooling, proxies and TLS, translation of urllib3 exceptions.
- `src/requests/auth.py`, `cookies.py`, `structures.py` (`CaseInsensitiveDict`), `exceptions.py`, `compat.py`, `status_codes.py`, `_types.py`.

## Tips
- The sandbox is offline, so real HTTP calls fail. Test by preparing requests (`requests.Request(...).prepare()`), calling helpers directly, or using `unittest.mock`.
- Some exceptions subclass both a requests exception and a standard one (for example `JSONDecodeError`). Keep the inheritance intact.
- urllib3 is an installed dependency. Never edit site-packages.
