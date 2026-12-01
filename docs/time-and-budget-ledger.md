# Time & Budget Ledger

**Status**: cross-cutting reference for Pillars 03, 05, 06, 07 and 11
**Updated**: 2026-11-22
**中文**: [time-and-budget-ledger.zh.md](time-and-budget-ledger.zh.md)

Pillars 03, 05, 06, 07 and 11 each define time limits and budgets. They
interact: a system can satisfy every pillar's local rule and still redeliver a
running task, kill a worker in the middle of an external effect, or overrun a
budget. This ledger puts every such value in one place and states how to
compare them.

---

## 1. Classify Every Value Before Comparing It

| Class | Meaning | Examples |
|---|---|---|
| **Per call** | Applies to one call; every retry gets a fresh one | `llm_call_timeout`, `tool_call_timeout` |
| **Per attempt** | Applies to one worker's attempt at a task | `task_soft_limit`, `task_hard_limit`, `lease_ttl` |
| **Shared** | One deadline consumed by everything nested inside it | `sub_agent_budget`, a parent wall-clock budget |
| **Cumulative** | Adds up across calls, retries, attempts and children | Turns, tool calls, tokens, `$` per case |

Comparing a per-call value with a shared or cumulative one without multiplying
by the number of calls is the most common ledger error. A chain such as
`budget > timeout` can hold while the budget is exceeded many times over.

---

## 2. Roles

The names below are roles, not settings of a particular library. Map each role
to the setting that implements it in your stack.

| Role | Class | Set by | Pillar |
|---|---|---|---|
| `llm_call_timeout`, `tool_call_timeout` | Per call | Model client, tool harness | 01, 06, 09 |
| `max_retries`, `total_backoff` | Multiplier on a per-call value | Each layer that retries | 06 |
| `uninterruptible_step` | Per attempt | Worker (longest stretch between checkpoints) | 05 |
| `sub_agent_budget` | Shared | Orchestrator | 04, 06 |
| `task_soft_limit`, `task_hard_limit` | Per attempt | Worker runtime | 06 |
| `termination_grace`, `pre_stop` | Per process shutdown | Deployment platform | 03 |
| `heartbeat_interval`, `lease_ttl` | Per attempt, renewed | Worker and state store | 07 |
| `stale_cleanup_threshold` | Per attempt (age-based reaper) | Control plane | 06, 07 |
| `redelivery_deadline` | Per delivery (a broker's visibility timeout) | Queue broker | 06 |
| `case_budget` | Cumulative | Budget ledger | 11 |

---

## 3. Rules

### R1 — A Scope Must Cover the Sum of What Runs Inside It

For a scope that runs calls one after another:

```text
scope_budget >= sum( call_timeout * (max_retries + 1) + total_backoff ) + overhead
```

Use this bound to validate configuration. At run time, enforce the scope as an
absolute deadline instead: each nested call gets
`min(own_timeout, deadline - now)`, and no call starts with less time than it
needs to be useful. Calls that run in parallel share wall-clock time, so the
bound takes the slowest branch; their cumulative costs still add up (R5).

Worked example: `llm_call_timeout = 300s`, `max_retries = 2`,
`tool_call_timeout = 120s`, up to 8 turns.

```text
8 * (300 * (2 + 1) + 120) = 8 * 1020 = 8160s
```

A `sub_agent_budget` of 1800s is larger than every single timeout above, yet
the worst case is about 4.5 times that budget unless it is enforced as a
deadline.

### R2 — Siblings Are Not Ordered

An LLM call and a tool call inside one turn are siblings. Neither has to be
longer than the other: a five-second lookup tool and a ten-minute reasoning
call are both legitimate. Compare each with its parent scope, never with each
other.

### R3 — The Per-Attempt Chain

```text
redelivery_deadline > stale_cleanup_threshold > task_hard_limit > task_soft_limit
task_hard_limit - task_soft_limit >= cleanup_reserve
task_soft_limit > every shared budget nested in one attempt
lease_ttl >= k * heartbeat_interval      (k = 3 is a common starting point)
```

- `redelivery_deadline > task_hard_limit`: otherwise the broker hands a task
  that is still running to a second worker.
- `cleanup_reserve`: the soft-limit signal must leave enough time to flush
  state before the hard kill.
- Lease expiry, judged on the state store's clock, is the primary signal for
  reclaiming an attempt (Pillar 07). `stale_cleanup_threshold` is an age-based
  backstop for records without a live lease. Because it measures age it must
  exceed `task_hard_limit`, and it stays ahead of broker redelivery so that a
  redelivered message finds the record released rather than still marked as
  running.
- `lease_ttl >= k * heartbeat_interval` tolerates `k - 1` missed heartbeats.

### R4 — Shutdown Waits for a Step, Not for a Task

```text
termination_grace >= pre_stop + uninterruptible_step + margin
```

Do not size the grace period to the longest task. Runs that last tens of
minutes or hours cannot be waited out by a rolling deploy, a node drain, or
preemptible capacity. A task longer than the grace period must checkpoint
(Pillar 05) and be resumed by a fenced successor (Pillar 07); an external
effect in flight when the process is killed becomes `RESULT_UNKNOWN`
(Pillar 06). Read the other way, the inequality is an upper bound on step
length: `uninterruptible_step <= termination_grace - pre_stop - margin`.

### R5 — Retries Multiply, and Cumulative Budgets Add

Client-library retries, application retries and queue redeliveries multiply:
three layers that each try three times make up to 27 calls. Give one layer the
retry budget for each failure class, or bound the product explicitly and count
it in R1.

Turns, tool calls, tokens and spend add up across parallel children. A
per-worker cap is not a task-wide cap; reserve against one shared budget
ledger (Pillar 11).

---

## 4. Verification Checklist

- [ ] One contract test reads the deployed configuration and asserts R1, R3
      and R4, including retry multiplication.
- [ ] A value the test cannot read is reported as `UNKNOWN` and fails the
      test; it is never treated as satisfied.
- [ ] Every scope budget is enforced as an absolute deadline at run time, and
      a test shows a nested call receives the remaining time rather than its
      full timeout.
- [ ] A shutdown test sends the termination signal to a worker whose task
      outlasts `termination_grace` and shows the task checkpoints and resumes
      under a new attempt.

---

## 5. Honest Limits (`does_not_prove`)

The ledger bounds time and count. It does not make an external effect safe to
repeat (Pillar 06), and it does not prove a budget is the right size for the
workload — only that the configured values cannot contradict each other.
