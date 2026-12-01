# Pillar 07 — Distributed State & Consistency (Leases, Fencing & Outbox)

**Updated**: 2026-11-23
**中文**: [07-distributed-state-and-consistency.zh.md](07-distributed-state-and-consistency.zh.md)

## 1. Demo vs Production Chasm

Single-worker prototypes mask race conditions. As soon as multiple API pods,
parallel sub-agents, or rolling deployments share task state, missing fencing
tokens, cross-`await` DB locks, and dual-write race conditions corrupt live
records silently.

## 2. Real Failure Modes

- **DEF-07-01 · Event-loop deadlock under parallel tool calls**: Upgrading to a smarter
  model that issues 3–5 concurrent tool calls exposed a latent deadlock where
  parallel sub-agents held a synchronous `SELECT ... FOR UPDATE` row lock
  across a remote `await` call on the same event loop.
- **DEF-07-02 · Zombie worker split-brain**: A slow worker wakes up after a GC/network
  pause and overwrites the state of a newer attempt that already took over.
- **DEF-07-03 · Silent lost events from premature cursor advance**: Polling loops advancing
  the deduplication cursor on *parse success* rather than *downstream commit
  success* silently drop events on transient errors.
- **DEF-07-04 · Runtime schema mutation**: Calling ORM `create_all()` at boot races across
  replicas and drifts silently from versioned migrations.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-07-01` | `DEF-07-02` | `CHK-07-02` | `L2` | `single-system` | `durable` | — |
| `PAT-07-02` | `DEF-07-02` | `CHK-07-01` | `L2` | `single-system` | `durable` | — |
| `PAT-07-03` | — | `CHK-07-05` | `L2` | `single-system` | `durable` | — |
| `PAT-07-04` | — | `CHK-07-06` | `L2` | `single-system` | `durable` | — |
| `PAT-07-05` | `DEF-07-04` | `CHK-07-01` `CHK-07-04` | `L2` | `single-system` | `durable` | — |
| `PAT-07-06` | `DEF-07-03` | `CHK-07-07` | `L2` | `single-system` | `durable` | — |
| `PAT-07-07` | `DEF-07-01` | `CHK-07-03` | `L2` | `single-system` | `durable` | — |

- **PAT-07-01 · Lease + Heartbeat + Monotonic Fencing Token (`generation`)**:
  - Workers acquire a time-bounded lease (`lease_expires_at`, incremented
    `generation`). Every state write validates `WHERE task_id = :id AND
    generation = :expected_gen` — stale zombies fail closed (`0 rows updated`).
  - Reclaim expired runs via lease expiry + heartbeat loss, judged on the
    state store's clock. An age-based `now - started_at` reaper is only a
    backstop for records without a live lease. Lease, heartbeat, and limit
    values are related in R3 of the
    [Time & Budget Ledger](../docs/time-and-budget-ledger.md).
- **PAT-07-02 · Single execution owner per domain object**: Enforce at most one active
  execution owner per Case/Task (a uniqueness constraint over active
  executions) and serialize per-session sandbox operations with an explicit
  lock.
- **PAT-07-03 · Local transaction + Outbox / Idempotent Inbox over 2PC**: Do not depend on
  distributed two-phase commit across services, brokers, and vendor APIs — most
  of them cannot participate, and a stalled coordinator blocks every
  participant. Write business state and the outbox event in one local DB
  transaction; publish asynchronously with idempotent consumers (dedup by
  `event_id`). The cost is eventual rather than immediate consistency for
  downstream consumers.
- **PAT-07-04 · Hot vs cold storage separation**: Keep operational hot state in the
  transactional database, cache, and event stream; offload large artifacts to
  object storage and heavy replay/analytics to an analytical store — never
  query analytical lakes on the transactional request path.
- **PAT-07-05 · Single schema authority**: Evolve persistent schemas strictly via versioned
  migrations tested against the real production database engine (its lock
  behavior does not reproduce on an embedded test database).
- **PAT-07-06 · Advance cursors only after side effects succeed**: Prefer retryable
  at-least-once delivery over silent event loss.
- **PAT-07-07 · No lock or transaction across a remote call**: Commit or roll back every
  database transaction and release every row lock before awaiting a remote
  HTTP, LLM, or tool call.

## 4. Production Checklist

- [ ] **CHK-07-01** Concurrency & row-lock tests run against the production database engine
      (not an embedded substitute).
- [ ] **CHK-07-02** Every worker state update checks a monotonic fencing token / `generation`.
- [ ] **CHK-07-03** Zero DB transactions or row locks stay open across remote HTTP/LLM awaits.
- [ ] **CHK-07-04** Startup verifies the schema migration version and forbids runtime schema
      auto-creation.
- [ ] **CHK-07-05** A crash between the state commit and the event publication
      loses no event, and delivering the same event twice changes consumer state
      once.
- [ ] **CHK-07-06** An architecture test fails the build when request-path code
      queries the analytical store.
- [ ] **CHK-07-07** A test fails the downstream write for one polled event and
      shows the cursor does not advance and the event is delivered again.

## 5. Honest Limits (`does_not_prove`)

Fencing tokens and Outbox guarantee internal state consistency; external
vendor side effects still require idempotent reconciliation (Pillar 06).
