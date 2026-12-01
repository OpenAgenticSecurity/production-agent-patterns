# Binding: PostgreSQL

**Slot**: transactional database
**Evidence**: single-system
**Verified**: nothing re-verified here; every default below is documented behavior
**Identifiers**: `PostgreSQL`, `SQLite`, `max_connections`, `FOR UPDATE`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-03-02` | `db_max_connections` | `max_connections` | Connections beyond the limit are refused, which surfaces during a rollout rather than at steady state (`DEF-03-02`) | `SHOW max_connections;` then [`probes/capacity_ledger.py`](../probes/capacity_ledger.py) |
| `PAT-07-02` | uniqueness constraint over active executions | a unique partial index on the owned object, restricted to active states | None; without it two workers can both claim | Migration review and a concurrent-claim test |
| `PAT-07-07` | no lock across a remote call | release every `SELECT ... FOR UPDATE` lock before a remote await | A row lock held across an await on one event loop deadlocks parallel tool calls (`DEF-07-01`) | Concurrency test on the real engine (`CHK-07-03`) |
| `PAT-07-05` | test on the production engine | run lock and concurrency tests on PostgreSQL, not on SQLite | SQLite locks the whole database instead of rows, so these defects stay hidden | A database service in CI (`CHK-07-01`) |
