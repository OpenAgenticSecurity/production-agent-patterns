# Pillar 06 — Retry, Timeout, Idempotency & Blast-Radius Control

**Updated**: 2026-11-23
**中文**: [06-retry-timeout-idempotency.zh.md](06-retry-timeout-idempotency.zh.md)

## 1. Demo vs Production Chasm

Across third-party APIs (Git, email, cloud, IAM, EDR, ticketing), network
timeouts leave operations in **`RESULT_UNKNOWN`** ("request transmitted, no
confirmation received"). Distributed exactly-once does not exist across vendor
APIs; blind retries duplicate real-world side effects.

## 2. Real Failure Modes

- **DEF-06-01 · Naive loop breakers kill valid runs**: Counting consecutive calls by bare
  `tool_id` aborts an agent legitimately reading three different files in a row.
- **DEF-06-02 · Inverted timeout chains**: Setting `task_soft_limit > task_hard_limit` or
  `task_hard_limit > redelivery_deadline` (the broker's visibility timeout)
  causes the broker to redeliver a still-running task to a second worker,
  executing side effects twice.
- **DEF-06-03 · Swallowed soft timeouts**: Catching `SoftTimeLimitExceeded` inside a broad
  `except Exception` blocks graceful cleanup until SIGKILL leaves dirty state.
- **DEF-06-04 · Blind retry on `RESULT_UNKNOWN`**: Retrying a timed-out `git push`,
  payment, firewall block, or ticket creation creates duplicate mutations.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-06-01` | `DEF-06-02` | `CHK-06-01` | `L2` | `derived` | `durable` | `AISVS 9.1.1` |
| `PAT-06-02` | — | `CHK-06-05` | `L1` | `single-system` | `durable` | — |
| `PAT-06-03` | `DEF-06-04` | `CHK-06-04` | `L2` | `derived` | `durable` | — |
| `PAT-06-04` | `DEF-06-04` | `CHK-06-02` `CHK-06-04` | `L2` | `single-system` | `durable` | — |
| `PAT-06-05` | `DEF-06-01` | `CHK-06-03` | `L1` | `single-system` | `durable` | `AISVS 9.1.2` |
| `PAT-06-06` | — | `CHK-06-06` | `L2` | `single-system` | `durable` | `AISVS 9.1.1, 9.2.3, 9.2.4, 9.6.3; ASI08` |
| `PAT-06-07` | `DEF-06-03` | `CHK-06-07` | `L2` | `single-system` | `durable` | — |

### PAT-06-01 · Encode the Time & Budget Ledger as a Contract Test

```text
redelivery_deadline > stale_cleanup_threshold > task_hard_limit > task_soft_limit
task_soft_limit > sub_agent_budget
sub_agent_budget >= sum( call_timeout * (max_retries + 1) + total_backoff ) + overhead
```

An LLM call and a tool call are siblings: each is bounded by the scope that
contains it, and neither has to outlast the other. A scope budget must cover
the sum of the calls inside it, retries included, or be enforced as an
absolute deadline. The full rules, including the shutdown bound, are in the
[Time & Budget Ledger](../docs/time-and-budget-ledger.md).

- **PAT-06-02 · Zero unbounded clients**: Set explicit connect, read, write, and pool
  timeouts on every LLM SDK, HTTP client, and cache socket.
- **PAT-06-03 · Classify before retrying, and give retries one owner**: Retry only
  failures known to be safe to repeat (idempotent reads, explicit retryable
  statuses), with capped exponential backoff plus jitter, honoring server
  retry hints. Client-library, application, and queue retries multiply; give
  one layer the retry budget for each failure class.
- **PAT-06-04 · Never blindly retry `RESULT_UNKNOWN` on mutations**:
  1. Record the intent durably **before** sending: an `ActionInvocation`
     carrying a deterministic **idempotency key** derived from
     `(task_id, step_id, canonical_args_hash)`.
  2. When a write times out, mark `RESULT_UNKNOWN` and run an independent
     **read-after-write reconciliation query** against the external system
     before deciding to replay, reconcile, or escalate to HITL.
  3. On resume, reconcile every recorded but unconfirmed invocation before
     asking the model for its next action. The key only deduplicates retries
     of the same proposal; a model that re-proposes the action with different
     arguments produces a new key.
- **PAT-06-05 · Parameter-aware tiered loop breakers**: Track repetition by
  `(tool_name, canonical_args_hash)` (never bare `tool_name`). On hitting the
  soft cap, inject structured recovery guidance; on hitting the hard cap, force
  synthesis of gathered facts rather than dying silently.
- **PAT-06-06 · Three-layer blast-radius governance**:
  1. **Pre-execution physical caps** independent of the LLM (max hosts/actions
     per hour; protected critical-asset denylist).
  2. **Reversible-first with TTL** (prefer time-bounded actions and register
     compensation/rollback handles *before* execution).
  3. **Out-of-band emergency stop** (`safety_epoch` invalidating active grants
     atomically outside the LLM loop).
- **PAT-06-07 · Soft-timeout signals must reach cleanup**: Catch the runtime's
  soft-timeout signal before any generic exception handler, flush state, and
  re-raise.

## 4. Production Checklist

- [ ] **CHK-06-01** Automated contract test enforces the Time & Budget Ledger rules against
      deployed configuration, including retry multiplication; a value it
      cannot read fails the test. Probe:
      [`probes/time_budget_ledger.py`](../probes/time_budget_ledger.py).
- [ ] **CHK-06-02** Every mutating tool records its intent before sending and defines an
      idempotency key + read-only state probe (and compensation action where
      supported).
- [ ] **CHK-06-03** Loop detector hashes `(tool_name, canonical_args)` and terminates cleanly.
- [ ] **CHK-06-04** Non-idempotent frontend/backend POSTs never auto-retry without an
      idempotency key.
- [ ] **CHK-06-05** At start-up every LLM, HTTP and cache client reports
      explicit connect, read, write and pool timeouts; a client with an unset
      timeout fails the check.
- [ ] **CHK-06-06** A planted run that tries to exceed the hourly action cap,
      touch a protected asset, and act after the emergency stop is triggered is
      blocked at each layer without the model's cooperation.
- [ ] **CHK-06-07** A test raises the soft-timeout signal inside a task whose
      code has a generic exception handler and shows that cleanup runs and the
      signal propagates.

## 5. Honest Limits (`does_not_prove`)

Many third-party APIs lack native idempotency keys or atomic rollback; where a
vendor cannot support reconciliation, lower autonomy and require human approval.
