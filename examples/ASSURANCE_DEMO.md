# First runnable candidate Assurance Claim

Run from repository root:

```bash
python3 -m examples.assurance_claim_demo
python3 -m unittest tests.test_assurance_claim_demo -v
```

The script reuses [ticket_workflow.py](ticket_workflow.py) and exercises a **local SQLite fixture**: unauthorized writes, a simulated lost reply after a commit, a local readback, an idempotent replay, and same-key payload conflict. Its JSON output contains a `claim` matching the **candidate** interchange envelope in [agentic-sdlc's experimental assurance contract](https://github.com/OpenAgenticSecurity/agentic-sdlc/tree/main/standards/assurance), plus a local `checks` detail map.

The positive fixture returns `PASS` only for its narrowly scoped in-memory assertion, `authority=candidate`, `trusted=false`. The mutation tests deliberately lie about a lost reply and replay result; the verifier must return `FAIL`.

**It does not prove:** external service semantics, actual identity enforcement, distributed concurrency, crash recovery, a persisted intent journal, external observer independence, environment provenance or any real production property. The next stage is a real adapter and a separate authoritative readback, not relabeling this script as production certification.
