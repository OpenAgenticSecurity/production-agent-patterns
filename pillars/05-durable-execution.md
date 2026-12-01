# Pillar 05 — Durable Execution (Checkpoints, Resume & Replay)

**Updated**: 2026-11-23
**中文**: [05-durable-execution.zh.md](05-durable-execution.zh.md)

## 1. Demo vs Production Chasm

A reasoning model's chain-of-thought is **single-turn ephemeral deduction**
living in RAM inside one HTTP call. Production agent workflows run for tens of
minutes or hours across browser disconnects, deploys, rate limits, and human
approval pauses — requiring an **explicit, persisted state machine**.

## 2. Real Failure Modes

- **DEF-05-01 · Browser disconnect kills background work**: Tying execution lifetime to an
  open WebSocket/SSE HTTP handler aborts long runs whenever a tab closes or
  network blips.
- **DEF-05-02 · Lost mid-flight plans**: Storing multi-step plans only in conversation prose
  or private model thinking blocks makes them unauditable, unresumable after a
  worker crash, and impossible to reconcile step-by-step.
- **DEF-05-03 · Orphaned child tasks**: Cancelling a parent run without propagating
  cancellation tokens leaves sub-agents and sandbox processes running and
  billing indefinitely.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-05-01` | `DEF-05-02` | `CHK-05-05` | `L2` | `single-system` | `durable` | — |
| `PAT-05-02` | `DEF-05-02` | `CHK-05-02` | `L2` | `derived` | `durable` | — |
| `PAT-05-03` | — | `CHK-05-02` | `L2` | `derived` | `durable` | — |
| `PAT-05-04` | — | `CHK-05-06` | `L2` | `derived` | `durable` | — |
| `PAT-05-05` | `DEF-05-02` `DEF-06-04` | `CHK-05-04` | `L2` | `derived` | `durable` | — |
| `PAT-05-06` | `DEF-05-01` | `CHK-05-01` | `L1` | `single-system` | `durable` | — |
| `PAT-05-07` | `DEF-05-02` | `CHK-05-07` | `L2` | `single-system` | `durable` | — |
| `PAT-05-08` | `DEF-05-03` | `CHK-05-03` | `L2` | `single-system` | `durable` | — |
| `PAT-05-09` | — | `CHK-05-08` | `L2` | `single-system` | `durable` | — |

### PAT-05-01 · Explicit Persisted Execution Hierarchy

```text
StrategicIntent -> Goal / Case -> Immutable PlanVersion -> PlanTask (DAG)
  -> TaskExecution -> Attempt -> ActionInvocation (with receipt/evidence ref)
```

### PAT-05-02 · First-Class Durable State Machines (One per Level)

```text
TaskExecution     PLANNED -> QUEUED -> RUNNING
                  RUNNING -> CHECKPOINTED -> QUEUED      (HITL / budget / timer wait, then resume)
                  RUNNING -> QUEUED                      (attempt failed retryably or lease expired)
                  RUNNING -> COMPLETED | FAILED_SAFE | FAILED_NEEDS_OPERATOR
                  any non-terminal -> CANCELLING -> CANCELLED
                  terminal: COMPLETED, FAILED_SAFE, FAILED_NEEDS_OPERATOR, CANCELLED

Attempt           CLAIMED -> RUNNING -> SUCCEEDED | FAILED | LEASE_EXPIRED | ABORTED
                  every end state is terminal; recovery starts a new Attempt
                  with generation + 1 and never revives an old one

ActionInvocation  INTENT_RECORDED -> CONFIRMED | NOT_APPLIED | RESULT_UNKNOWN
                  RESULT_UNKNOWN -> RECONCILING -> CONFIRMED | NOT_APPLIED | ESCALATED
                  ESCALATED -> CONFIRMED | NOT_APPLIED    (human decision)
                  terminal: CONFIRMED, NOT_APPLIED
                  found in INTENT_RECORDED after a crash => RESULT_UNKNOWN
```

- **PAT-05-03 · Terminal states are outcomes; resting states are obligations**:
  `CHECKPOINTED`, `CANCELLING`, `RESULT_UNKNOWN`, `RECONCILING`, and
  `ESCALATED` are resting states. Each has an owner and a deadline, and a
  sweeper escalates anything that rests past its deadline. A `TaskExecution`
  may not enter a terminal state while one of its `ActionInvocation`s is
  unresolved; if resolution is impossible it ends in `FAILED_NEEDS_OPERATOR`,
  never in `FAILED_SAFE`.
- **PAT-05-04 · One invocation per observable effect**: Model each externally observable
  effect as its own `ActionInvocation`, so that partial success of a batch is
  recorded per target and never hidden inside one state.
- **PAT-05-05 · Journal before effect, resume from the journal**: Persist every step's
  intent before running it and its result after. On resume, completed steps are
  read from the journal — they are not re-executed, and the model is not asked
  for them again — and unresolved effectful steps are reconciled first
  (Pillar 06). Record the plan, prompt, tool-schema, and policy versions each
  attempt ran under, and re-validate grants and policy before continuing a run
  that was paused across a deploy or a policy change.
- **PAT-05-06 · Decouple UI connection from execution**: Persist work into the durable task
  store and worker queue; clients attach/detach to an append-only event stream
  with sequence cursors (`Last-Event-ID`) to resume live updates cleanly.
- **PAT-05-07 · Immutable plan revisions**: Re-planning creates a new versioned
  `PlanVersion` rather than mutating history in place, enabling exact audit
  replay.
- **PAT-05-08 · Deadline & cancellation propagation**: Divide parent wall-clock budgets
  across sequential batches; propagate cancellation signals down to child runs,
  remote tools, and sandbox processes, and verify workers actually stopped.
  Keep the longest stretch between checkpoints inside the shutdown bound (R4
  in the [Time & Budget Ledger](../docs/time-and-budget-ledger.md)).
- **PAT-05-09 · Rollback before failure write**: If a database error aborts a long task,
  explicitly roll back the broken transaction before writing the terminal
  failure state; otherwise that write fails too and the task stays `RUNNING`
  forever.

## 4. Production Checklist

- [ ] **CHK-05-01** Closing the browser or restarting the API process does not interrupt an
      in-flight agent execution.
- [ ] **CHK-05-02** Every state transition is persisted atomically and checked against a
      transition table that rejects illegal moves; every resting state
      (`CHECKPOINTED`, `CANCELLING`, `RESULT_UNKNOWN`) has an owner and a
      deadline.
- [ ] **CHK-05-03** Cancellation test proves child workers and sandbox processes terminate
      and release resources.
- [ ] **CHK-05-04** Crash-recovery test restarts a worker mid-run and verifies clean resume:
      completed steps are not repeated, and unresolved effects are reconciled
      before the model continues.
- [ ] **CHK-05-05** For a finished run, every recorded external effect can be
      traced from its `ActionInvocation` up through attempt, execution, task and
      plan version to the goal, and no record is orphaned.
- [ ] **CHK-05-06** A batch action that succeeds on some targets and fails on
      others is recorded as one invocation per target, each with its own
      outcome.
- [ ] **CHK-05-07** Re-planning in the middle of a run creates a new
      `PlanVersion`; a test shows the earlier version is unchanged and still
      readable.
- [ ] **CHK-05-08** A test injects a database error in the middle of a task and
      shows the execution ends in a failure state instead of staying `RUNNING`.

## 5. Honest Limits (`does_not_prove`)

Persisting state guarantees recoverability of internal control flow; external
side effects still require idempotency and reconciliation (Pillar 06). Resuming
from a journal reproduces recorded results, not model behavior: after a model,
prompt, or tool change, the continuation may differ from what the original run
would have done.
