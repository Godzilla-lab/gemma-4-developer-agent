# httpx (encode/httpx)

The httpx code base has been restructured, so check the real layout with `ls src/ src/*/` before trusting any path below. The one public task used a `src/httpx/` package with modules such as `_network.py`, `_parsers.py`, `_pool.py` and `_server.py`, plus a parallel async package `src/ahttpx/` with the same module names.

## Tips
- Sync and async code live in parallel modules (for example `src/httpx/_pool.py` and `src/ahttpx/_pool.py`). A change to one almost always needs the same change in the other.
- Older layouts use `httpx/_client.py` (`Client`, `AsyncClient`), `_models.py` (`Request`, `Response`, `Headers`), `_urls.py`, `_content.py`, `_decoders.py`, `_config.py` and `_transports/`.
- The sandbox is offline. Reproduce by constructing request, response and URL objects directly, or with a mock transport if one exists.
- The harness disables the anyio pytest plugin. For quick async repros, use `asyncio.run(...)`.
- Public names are re-exported from the package `__init__.py` and listed in `__all__`.
