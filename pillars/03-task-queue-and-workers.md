# Pillar 03 — Task Queue & Workers (Concurrency, Pools & Graceful Shutdown)

**Updated**: 2026-11-23
**中文**: [03-task-queue-and-workers.zh.md](03-task-queue-and-workers.zh.md)

## 1. Demo vs Production Chasm

AI-written backends pass unit tests at P50 scale (a handful of events, a few
dozen rows, tens of seconds) and collapse in production under P99 concurrency
and **multiplicative resource ledgers** that no single-file diff reveals.

## 2. Real Failure Modes

- **DEF-03-01 · Idle system overload**: `<60s` periodic beat tasks opening claim
  transactions and writing result-backend rows saturate DB/Redis even when zero
  users are active.
- **DEF-03-02 · Connection-pool math overflow**: Adding worker replicas without recalculating
  `sum(processes * (pool_size + max_overflow)) * rollout_factor` exhausts
  PostgreSQL `max_connections` during rolling deployments.
- **DEF-03-03 · Event-loop starvation & premature SIGKILL**: Synchronous DB/Redis calls
  inside `async def` freeze concurrent requests; Kubernetes' default 30-second
  `terminationGracePeriodSeconds` SIGKILLs long agent workers mid-task on every
  deploy.
- **DEF-03-04 · Startup install delays**: Running package installs (`uv run` / `pip`) inside
  container entrypoints adds minutes to cold starts and fails on network blips.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-03-01` | — | `CHK-03-05` | `L2` | `single-system` | `durable` | — |
| `PAT-03-02` | `DEF-03-02` | `CHK-03-01` | `L2` | `single-system` | `durable` | — |
| `PAT-03-03` | `DEF-03-03` | `CHK-03-06` | `L2` | `single-system` | `durable` | — |
| `PAT-03-04` | `DEF-03-01` | `CHK-03-02` `CHK-03-04` | `L2` | `single-system` | `durable` | — |
| `PAT-03-05` | — | `CHK-03-07` | `L2` | `single-system` | `durable` | — |
| `PAT-03-06` | `DEF-03-03` | `CHK-03-03` | `L1` | `single-system` | `durable` | — |

- **PAT-03-01 · Dedicated workload queues**: Separate long-running agent jobs, interactive
  API tasks, messaging/webhooks, and governed control loops onto distinct queues
  so slow agent runs never starve interactive traffic.
- **PAT-03-02 · Multiplicative capacity ledger (enforce via contract test)**:
  ```text
  sum(processes * max_connections_per_process) * rollout_factor <= headroom * db_max_connections
  ```
  `max_connections_per_process` is the pool size plus any overflow allowance.
  `headroom` (e.g., 0.7) leaves room for migrations, admin sessions, and other
  clients. `rollout_factor` counts old and new replicas that are alive together
  during a deploy.
- **PAT-03-03 · Graceful shutdown & probe separation**:
  - Use a startup probe for slow boot, a lightweight liveness probe (heartbeat
    file, never heavy database or broker pings), and a readiness probe for
    traffic admission.
  - Deliver the termination signal straight to the server process, with no
    shell wrapper in between, and keep
    `termination_grace >= pre_stop + uninterruptible_step + margin`.
    Do not size the grace period to the longest task: a task that outlasts it
    must checkpoint and resume under a fenced successor (Pillars 05 and 07; see
    R4 in the [Time & Budget Ledger](../docs/time-and-budget-ledger.md)).
- **PAT-03-04 · Keep idle systems silent**: Scheduled tasks running more often than once
  per minute must run a lightweight read-only existence probe before opening a
  write transaction, and must not write result records when there is nothing
  to do; gate off orphan schedules when their upstream writer is disabled.
- **PAT-03-05 · Fail-closed worker boot**: Verify single/multi-tenant mode and the current
  schema migration version before consuming a single queued message; recycle
  workers after a bounded number of tasks and a bounded memory growth.
- **PAT-03-06 · No blocking I/O on the event loop**: Synchronous database, cache, or HTTP
  calls never run inside asynchronous handlers; use asynchronous clients or
  move the call off the loop.

## 4. Production Checklist

- [ ] **CHK-03-01** Contract test asserts the full cross-process DB connection pool ledger.
      Probe: [`probes/capacity_ledger.py`](../probes/capacity_ledger.py).
- [ ] **CHK-03-02** Unit test asserts `<60s` periodic tasks use read-only probes and disable
      result-store writes.
- [ ] **CHK-03-03** Static lint forbids synchronous database sessions inside asynchronous
      handlers.
- [ ] **CHK-03-04** Staging idle telemetry checked with zero traffic: database, cache, and
      task rates must stay near zero.
- [ ] **CHK-03-05** A load test saturates the queue for long-running agent jobs
      and shows interactive requests still meet their latency target.
- [ ] **CHK-03-06** A shutdown test sends the termination signal to a worker in
      the middle of a task and shows the signal reaches the server process, the
      task checkpoints within the grace period, and it resumes under a new
      attempt; the liveness probe is shown not to depend on the database or
      broker.
- [ ] **CHK-03-07** A worker started against a database at the wrong schema
      migration version, or with a tenant mode that contradicts its
      configuration, refuses to consume any message.

## 5. Honest Limits (`does_not_prove`)

Queue and pool budgets prevent local resource collapse; cross-service
consistency and stale worker overwrites require Pillar 07. This pillar does not
yet cover admission control, load shedding, or per-tenant fairness: dedicated
queues separate workloads but do not bound them.
