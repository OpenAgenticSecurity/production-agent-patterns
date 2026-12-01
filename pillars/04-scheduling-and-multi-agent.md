# Pillar 04 — Multi-Agent Orchestration, Delegation & HITL

**Updated**: 2026-11-23
**中文**: [04-scheduling-and-multi-agent.zh.md](04-scheduling-and-multi-agent.zh.md)

## 1. Demo vs Production Chasm

Putting five instances of the same base model into a free-form group chat rarely
produces "emergent intelligence" — it produces **negative emergence**: shared
blind spots, sycophantic hallucination amplification, telephone-game detail
loss, and unbounded delegation cost. Meanwhile, naive synchronous `ask_human`
prompts turn alert fatigue into **rubber-stamp approval fatigue**.

## 2. Real Failure Modes

- **DEF-04-01 · Forked subagent token burn**: Nested subagents inheriting full parent
  transcripts repeatedly copy multi-MB histories (observed incident: ~260M
  tokens burned in one hour from an 8× transcript fork cascade).
- **DEF-04-02 · Silent blackboard overwrites**: Multiple workers writing freely to shared
  keys mask contradictory findings instead of surfacing disagreements.
- **DEF-04-03 · Approval fatigue**: Popping 200 blocking approvals/day trains operators to
  click "Approve" in 1.5 seconds — creating a false compliance record of human
  oversight.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-04-01` | `DEF-04-01` | `CHK-04-01` | `L1` | `single-system` | `durable` | — |
| `PAT-04-02` | `DEF-04-01` | `CHK-04-01` | `L1` | `single-system` | `durable` | `AISVS 9.5.5; ASI07, ASI08` |
| `PAT-04-03` | `DEF-04-02` | `CHK-04-02` `CHK-04-03` | `L2` | `single-system` | `durable` | — |
| `PAT-04-04` | `DEF-04-03` | `CHK-04-04` | `L2` | `single-system` | `durable` | `AISVS 9.2.1, 9.2.2; ASI09` |

```text
Supervisor (no raw multi-MB log tools; sees concise summaries only)
  |-- clean TaskEnvelope (zero parent transcript, explicit scope & stop criteria) --> Sub-Agent A (least-privilege intersection)
  |-- clean TaskEnvelope (bounded fan-out <= N, no nested supervisor spawning)   --> Sub-Agent B (sandbox / telemetry tools)
                                                                                         |
  Append-Only Structured Blackboard (single-writer key ownership; non-owner write => explicit `conflict`)
                                                                                         |
  Deterministic Harness Aggregator (surfaces conclusions + conflicts + unresolved + unverified runs)
```

- **PAT-04-01 · Isolation over group chat**: Sub-agents start with a clean `TaskEnvelope`,
  never full supervisor chat history. Keep raw high-volume log/sandbox tools
  exclusively on specialist sub-agents so supervisor attention stays unpolluted.
  The trade-off is lost context: the envelope must carry every constraint and
  prior decision the child needs, and sub-tasks that depend on each other's
  intermediate decisions belong in one context instead of separate agents.
- **PAT-04-02 · Strict delegation topology**: Explicit team roster only; forbid recursive
  supervisor-spawning-supervisor; enforce hard fan-out caps; derive child tool
  and data permissions as the **intersection** of parent and child scopes.
- **PAT-04-03 · Preserve disagreement for falsification**: Use an append-only blackboard
  with single-writer key ownership; record conflicting claims as explicit
  `conflict` events and resolve them with external tool/sandbox evidence, never
  majority voting.
- **PAT-04-04 · Anti-approval-fatigue HITL**:
  - Interrupt humans **only** for irreversible or high-blast-radius actions;
    extract approvals out of chat into an asynchronous work queue with SLA and
    escalation (`decision` / `input` / `review` / `notification`).
  - Render a **15-second decision card** answering five fixed fields: exact
    action, affected assets (blast radius), linked evidence, rollback path, and
    consequence of inaction.
  - Monitor **rubber-stamp rate** (e.g., `<2s` dwell time + `100%` approval) as
    a governance failure signal.

## 4. Production Checklist

- [ ] **CHK-04-01** Sub-agent prompts are self-contained (`TaskEnvelope`) and explicitly
      forbid nested sub-agent spawning.
- [ ] **CHK-04-02** Blackboard writes enforce single-writer ownership and emit `conflict` on
      disagreement; external untrusted data cannot directly write decisions.
- [ ] **CHK-04-03** Final reports deterministically include unresolved items and unverified
      runs from the delegation ledger.
- [ ] **CHK-04-04** HITL approval cards show blast radius + rollback and track review dwell
      time.

## 5. Honest Limits (`does_not_prove`)

If a single clean context can complete the task reliably, splitting into
multiple agents adds latency and coordination overhead with negative ROI.
