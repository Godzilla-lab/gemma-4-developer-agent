# httpx (encode/httpx) and httpcore

## Layout
- `httpx/_client.py`: `Client` and `AsyncClient`. Almost every behavior exists twice, once sync and once async; fix both.
- `httpx/_models.py`: `Request`, `Response`, `Headers`, `Cookies`. Encoding, `.text`, `.json()`, `raise_for_status`, streaming reads.
- `httpx/_urls.py` and `httpx/_urlparse.py`: `URL` and `QueryParams` parsing, normalization and percent-encoding.
- `httpx/_content.py`: building request bodies (`encode_request`, `encode_json`, `encode_urlencoded_data`, `encode_multipart_data`).
- `httpx/_multipart.py`: multipart form encoding.
- `httpx/_decoders.py`: content decoders (gzip, deflate, brotli, zstd) and text decoding.
- `httpx/_config.py`: `Timeout`, `Limits`, `Proxy`, SSL context creation.
- `httpx/_transports/`: `HTTPTransport`, `AsyncHTTPTransport`, `MockTransport`, `WSGITransport`, `ASGITransport`.
- `httpx/_utils.py`, `httpx/_exceptions.py`, `httpx/_auth.py`, `httpx/_api.py` (top-level `httpx.get` and friends).

## Tips
- The sandbox is offline. Reproduce with `httpx.MockTransport(handler)` or by constructing `httpx.Request`, `httpx.Response` and `httpx.URL` objects directly.
- Async tests use `pytest.mark.anyio`, but the harness disables the anyio plugin. For quick async repros, use `asyncio.run(...)`.
- Public names are re-exported from `httpx/__init__.py` and listed in `__all__`.
