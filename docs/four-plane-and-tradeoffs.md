# Four-Plane Architecture & Cross-Cutting Trade-Offs

**Status**: foundational architecture reference
**Updated**: 2026-11-23
**中文**: [four-plane-and-tradeoffs.zh.md](four-plane-and-tradeoffs.zh.md)

All twelve pillars in `pillars/` rest on four cross-cutting architectural
decisions that separate durable production agent platforms from brittle demos.

---

## 1. The Four-Plane Separation Model

Do not collapse reasoning, authorization, tool execution, and long-term facts
into one unguarded service or one flat prompt:

```text
+-------------------------------------------------------------------------+
| COGNITION PLANE (Advisory Only)                                         |
|   Planning drafts · MemoryClaims (unverified/observed/validated)        |
|   Rule: proposes actions & advice — NEVER mutates authoritative state   |
+------------------------------------+------------------------------------+
                                     | proposals only
                                     v
+-------------------------------------------------------------------------+
| CONTROL PLANE (Governance & Authoritative State)                        |
|   Business Objects (Case/Task/Queue) · Policy Gate · Grants · HITL      |
|   Multi-Agent Orchestration · Budget & Emergency Stop (safety_epoch)    |
+------------------+-----------------------------------+------------------+
                   | signed scoped Grant               | fact queries
                   v                                   |
+----------------------------------+   +----------------------------------+
| EXECUTION PLANE (Side Effects)   |   | FACT PLANE (Data & Evidence)     |
|   Tiered Semantic Tools · MCP    |-->|   Append-only evidence & lineage |
|   Hardened Sandboxes             |   |   Knowledge packs · Replay store |
|   Independent read-after-write   |   |   Rule: NEVER in hot OLTP path   |
+----------------------------------+   +----------------------------------+
```

**Core trade-off**: Lock in these four conceptual boundaries from day one, but
**scale repository/service splitting with real customer demand** — splitting
into four deployed microservices too early burns engineering bandwidth on
cross-service glue before product-market fit.

---

## 2. Object / Workflow-First Over Chat-First

- **Chat-First** demos fast and handles ad-hoc follow-ups well, but breaks
  enterprise collaboration: teammates cannot hand off 80-turn transcripts,
  deduplicate alert storms, enforce SLAs, or audit why a destructive change ran.
- **Correct hybrid**: Every authoritative state belongs to a structured domain
  object (`Case`, `Task`, `Evidence`, `Decision`, `Remediation`) with a single
  execution owner. Chat attaches to that object as an **explorer and proposer**
  — never as an authority that mutates state outside the object state machine.

---

## 3. Build Thick vs Build Thin Against Model Leaps

Frontier models jump every 3–6 months. Architecture must compound with smarter
models instead of becoming dead weight:

| Build **Thick** (Compounds as Models Improve) | Build **Thin & Deletable** (Model-Workaround Glue) |
|---|---|
| Canonical fact plane, entity resolution & replayable evidence | Heavy hand-crafted prompt chains patching current model quirks |
| Deterministic governance kernel (Policy Gate, Grants, HITL, Kill Switch) | Rigid single-step prompt templates & brittle formatting hacks |
| Hardened sandboxes, semantic tool harnesses & enterprise connectors | Pure LLM-judging-LLM "anti-hallucination" wrapper layers |
| Private business-loop feedback, dynamic trajectory replay & eval suites | Over-abstracted cognitive layers with zero measured gain |

---

## 4. Day-0 to Day-30 Rollout Discipline

Production agent rollouts fail less from missing end-state ambition than from
heavy Day-1 friction:

- **Day 0–3 (Zero write access, immediate proof)**: Ingest 1–2 highest-pain
  read-only data sources and deliver cited, clickable evidence reports in
  minutes instead of hours.
- **Day 4–14 (Shadow mode on 2–3 bounded workflows)**: Run read-only shadow
  automation to expose real coverage gaps and collect baseline accuracy without
  taking automated side effects.
- **Day 15–30 (Narrow closed loop)**: Graduate recurring analyst corrections
  into scoped skills/policies with measurable before/after accuracy — earn
  write autonomy one `(action_risk x asset_criticality)` cell at a time.

---

## 5. Where Each Pillar Sits

The agent loop is not a plane of its own. The model call belongs to cognition:
it proposes. The loop driver that holds turn state and validates proposals
belongs to control. Tool execution belongs to execution.

| Pillar | Primary plane | Also touches | Why |
|---|---|---|---|
| 01 Agent Runtime | Control | Cognition, Execution | The loop driver, turn state and validator are control; the model call is cognition; the executor is execution |
| 02 Context & State | Cognition | Fact | Context assembly and `MemoryClaim`s are cognition; grounded facts and spilled outputs live in the fact plane |
| 03 Task Queue & Workers | Control | Execution | Queues carry control-plane work; workers run execution-plane jobs |
| 04 Multi-Agent Orchestration & HITL | Control | Cognition | Delegation, the blackboard and approvals are control; sub-agent reasoning is cognition |
| 05 Durable Execution | Control | — | It is the authoritative state of a run |
| 06 Retry, Timeout & Idempotency | Control | Execution | Budgets and reconciliation decisions are control; the effect itself happens in execution |
| 07 Distributed State & Consistency | Control | Fact | Leases and ownership are control; hot and cold separation keeps analytics in the fact plane |
| 08 Sandbox & Execution Env | Execution | — | It is where side effects run |
| 09 Tool Infrastructure & MCP | Execution | Control | The harness executes; manifests and grants are checked by control |
| 10 Permissions, Security & Secrets | Control | Execution | The decision point is control; the enforcement point is execution |
| 11 Observability & Debugging | Fact | Control | Traces and evidence are facts; budget enforcement is control |
| 12 Evaluation & Replay | Fact | Cognition, Control | The replay store and metrics are facts; learning is cognition; adoption is gated by control |

This mapping is read off the plane definitions in section 1. A system that
splits its services differently keeps the same write-authority rules.
