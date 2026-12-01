# Glossary

**Status**: one definition per term; the pillars use these terms without redefining them
**Updated**: 2026-12-01
**中文**: [glossary.zh.md](glossary.zh.md)

| Term | Definition | Home |
|---|---|---|
| `ActionInvocation` | One externally observable effect requested by an agent. It is recorded before it is sent and ends as `CONFIRMED` or `NOT_APPLIED`. | Pillars 05, 06 |
| `Attempt` | One worker's claim on a `TaskExecution`, fenced by a `generation`. An attempt that has ended is never revived. | Pillars 05, 07 |
| Binding | The mapping from a role in the kernel to a setting or API of one concrete stack. | [`bindings/`](../bindings/README.md) |
| Blackboard | The append-only shared record of multi-agent findings. Each key has a single writer; a write by anyone else is recorded as a `conflict`. | Pillar 04 |
| Budget ledger | One shared, atomic record against which turns, tool calls, tokens, sandbox seconds and spend are reserved and reconciled across parallel workers. | Pillar 11 |
| Canary probe | A harmless input with a known correct answer, injected in production to measure silent misses. | Pillar 12 |
| Capability manifest | The digest-pinned declaration of a tool's `effect`, `reads_sensitivity`, `egress` and `returns_untrusted`. | Pillar 09 |
| `Case` | The authoritative domain object a run works on. Chat attaches to it and never changes it outside its state machine. | [Four-plane model](four-plane-and-tradeoffs.md) |
| Confused deputy | The threat model in which the model holds authority and attacker-controlled content steers it into misusing that authority. | Pillar 10 |
| Context lane | A partition of the context window with its own authority and retention rule. | Pillar 02 |
| Decision card | The approval view with five fixed fields: exact action, affected assets, linked evidence, rollback path, consequence of inaction. | Pillar 04 |
| Fencing token (`generation`) | A number that increases with every new lease. Every state write must present the current one, so a stale worker's write is rejected. | Pillar 07 |
| Grant | A signed, scoped authorization that the control plane issues for one action, bound to its canonical argument hash. | Pillar 10 |
| HITL | Human in the loop: a person decides, supplies input, or reviews before the run continues. | Pillar 04 |
| Idempotency key | A deterministic key derived from `(task_id, step_id, canonical_args_hash)`. It deduplicates retries of the same proposal and nothing else. | Pillar 06 |
| Illustration | A local program that walks one path through the vocabulary. It is not a probe and it does not show that a deployment holds. | [`examples/ticket_workflow.py`](../examples/ticket_workflow.py) |
| Lease | A time-bounded claim on a task, kept alive by heartbeats and judged on the state store's clock. | Pillar 07 |
| `MemoryClaim` | A long-term memory record with a trust state (`unverified`, `observed`, `validated`, `deprecated`). It advises and never overrides authoritative state. | Pillar 02 |
| Outbox and inbox | Outbox: an event row written in the same local transaction as the business state and published afterwards. Inbox: deduplication by `event_id` on the consumer side. | Pillar 07 |
| PDP and PEP | Policy decision point, which decides and fails closed, and policy enforcement point, which executes only what was decided. | Pillar 10 |
| `PlanVersion` | An immutable revision of a plan. Re-planning creates a new version instead of editing the old one. | Pillar 05 |
| Probe | An executable, dependency-free check that answers `PASS`, `FAIL` or `UNKNOWN`. | [`probes/`](../probes/README.md) |
| Reconciliation | An independent read against the external system that settles whether an effect was applied, before anything is retried. | Pillar 06 |
| Resting state | A state that is not terminal and must be left: it has an owner and a deadline. `CHECKPOINTED`, `CANCELLING`, `RESULT_UNKNOWN`, `RECONCILING` and `ESCALATED` are resting states. | Pillar 05 |
| `RESULT_UNKNOWN` | The state of an effect whose request was sent and whose outcome was not observed. It is reconciled; it is never retried blindly and never counted as success. | Pillars 05, 06 |
| Rubber-stamp rate | The share of approvals granted with almost no dwell time. A high rate is a governance failure, not evidence of oversight. | Pillar 04 |
| `safety_epoch` | The out-of-band emergency stop, held outside the model loop. Changing it revokes grants, halts queued and running work, restricts egress, quarantines poisoned memory, and preserves evidence. | Pillars 06, 10 |
| `SecretRef` | An opaque reference to a secret, resolved inside the workload boundary. The secret itself never enters prompts, logs or receipts. | Pillar 10 |
| Spillover | Moving an oversized tool output to storage and giving the model a reference it can read back in byte slices. | Pillars 02, 09 |
| Taint | A mark recording that a session has read sensitive data or that content is untrusted. It drives egress restrictions. | Pillar 10 |
| `TaskEnvelope` | The self-contained brief a sub-agent starts from: scope, constraints, prior decisions and stop criteria, with no parent transcript. | Pillar 04 |
| `TaskExecution` | One logical execution of a plan task. It survives across attempts and owns the terminal outcome. | Pillar 05 |
| Time & budget ledger | The single place where time limits and budgets are classified and compared. | [Ledger](time-and-budget-ledger.md) |
