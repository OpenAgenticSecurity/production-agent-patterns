# Binding: SQLAlchemy

**Slot**: database access layer
**Evidence**: single-system
**Verified**: defaults read by introspection on 2026-11-23 from sqlalchemy 2.0.49
**Identifiers**: `SQLAlchemy`, `pool_size`, `max_overflow`, `QueuePool`, `create_all`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-03-02` | `max_connections_per_process` | `pool_size + max_overflow` per engine, per process | `QueuePool` defaults to 5 + 10, which is 15 connections per process (verified) | Multiply by processes and replicas with [`probes/capacity_ledger.py`](../probes/capacity_ledger.py) |
| `PAT-07-05` | no runtime schema auto-creation | never call `Base.metadata.create_all()` at boot | It races across replicas and drifts from versioned migrations (`DEF-07-04`) | Search for `create_all` outside tests (`CHK-07-04`) |
| `PAT-05-09` | roll back before writing the failure state | `session.rollback()` before the terminal write | After a failed flush the session rejects further statements until it is rolled back (documented) | Test that injects a database error in the middle of a task |
