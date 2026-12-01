# Binding: Python (asyncio and httpx)

**Slot**: service runtime and HTTP client
**Evidence**: single-system
**Verified**: defaults read by introspection on 2026-11-23 from Python 3.11.4 and httpx 0.28.1
**Identifiers**: `httpx`, `asyncio`, `ResourceWarning`, `async def`, `async with`, `errors="replace"`, `ASYNC`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-01-05` | one scoped owner per client | `async with httpx.AsyncClient(...)`, or one client owned by the application lifespan | A client created per turn and never closed fails later with `RuntimeError: Event loop is closed` (`DEF-01-04`) | `CHK-01-04` |
| `CHK-01-04` | a leaked-client warning fails the tests | `-W error::ResourceWarning`, or the equivalent `filterwarnings` entry of the test runner | The warning is ignored by default (documented) | Run the suite with the flag |
| `PAT-06-02` | explicit client timeouts | `httpx.Timeout(connect=..., read=..., write=..., pool=...)` | httpx defaults to 5 seconds for every phase (verified); a model call needs a deliberate read timeout rather than this default or none | Print the effective timeout of each client at start-up |
| `PAT-03-06` | no blocking I/O on the event loop | no synchronous database or HTTP call inside `async def`; lint with the `ASYNC` rule set | A synchronous call inside a coroutine freezes every concurrent request (`DEF-03-03`) | `CHK-03-03` |
| `PAT-08-04` | tolerant output decoding | `bytes.decode("utf-8", errors="replace")` | `errors` defaults to strict, so one invalid byte raises (verified) | Feed invalid bytes through the terminal reader |
