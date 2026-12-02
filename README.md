# OpenAgenticSecurity — Production Agent Patterns

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

**English** | [中文](README.zh.md)

**[Start with a failed write and apply the pattern to your project](docs/quickstart.md)** · [Runnable candidate Assurance demo](https://github.com/OpenAgenticSecurity/production-agent-patterns/blob/main/examples/ASSURANCE_DEMO.md) · [Adoption & Assurance Boundaries](docs/adoption-and-assurance.md)

A field guide for teams building and operating self-hosted agent runtimes. Start with a failure, find the corresponding hardening, and take the verification procedure back to your service. Use it when an agent starts writing to external systems, needs to recover across processes, or serves real tenants.

For the engineering decisions behind this work, see [Agentic Assurance Engineering](https://fz.cool/agentic-software-engineering-real-sdlc/) (Chinese). For how coding agents submit and ship changes, see [agentic-sdlc](https://github.com/OpenAgenticSecurity/agentic-sdlc). For building or operating the agent itself, start with the quickstart above or use the [companion guide](docs/companions.md) to pick an entry point.

---

## Why This Exists

In the agent platform these patterns were distilled from, code that calls an LLM API is a small minority of the codebase — our rough estimate is **5%–10%**. The rest is traditional software engineering: distributed scheduling, durable state machines, context-lane isolation, backpressure, sandboxes, zero-trust tool harnesses, cost ceilings, and anti-Goodhart evaluation.

---

## Scope and Evidence

- **In scope**: agent runtimes you build and operate yourself — long-running, multi-tenant, and able to cause side effects in external systems.
- **Not the source of these patterns**: consumer chat assistants, single-user coding assistants, voice agents, and browser- or computer-use agents. Some material transfers; none of it was derived from them.
- **Evidence**: the failure modes come from one production platform in a security-operations setting (Python services, queue workers, PostgreSQL, Kubernetes, container sandboxes), except where a bullet is marked as publicly reported. Numbers without a citation are observations or estimates from that single system, not industry statistics. Every entry is a candidate until three independent systems report it (see [docs/format.md](docs/format.md)).
- **Stack names stay out of the invariants**: sections 3 and 4 of every pillar are written in role terms. Library, database, and orchestrator names appear only in observed defects and in [bindings/](bindings/README.md); equivalents exist on other stacks.
- **Recommended defaults, not universal optima**: each pillar states a default and its limits (`does_not_prove`). Where we know a default trades one cost for another, the pillar says so.
- **Separate from runtime libraries.** Libraries for untrusted-output framing, MCP client checks, sandbox harnesses, and caller identity belong in other repositories. They are outside this repository. Code there does not change an evidence grade here.

---

## How to Use It

- **Start from a defect.** [docs/catalog.md](docs/catalog.md) lists every observed defect with the pattern that fixes it and the check that verifies the fix.
- **Pick a level.** `L1` before a pilot on real data, `L2` before side effects for real tenants, `L3` for high autonomy or hostile code. The catalog lists the patterns assigned to each level; a short list means few patterns are assigned, not that the level needs little. [docs/format.md](docs/format.md) defines the levels.
- **Map it to your stack.** The pillars state invariants in role terms. [bindings/](bindings/README.md) says what each role is called on Celery, SQLAlchemy, PostgreSQL, Kubernetes, Docker, OpenSSH and Python, and which default violates it.
- **Run a probe when one exists.** The executable probes are [`probes/compaction_threshold.py`](probes/compaction_threshold.py) (`CHK-02-01`), [`probes/capacity_ledger.py`](probes/capacity_ledger.py) (`CHK-03-01`) and [`probes/time_budget_ledger.py`](probes/time_budget_ledger.py) (`CHK-06-01`). Each answers `PASS`, `FAIL` or `UNKNOWN`, and `UNKNOWN` is never `PASS`. Every other `CHK` is a procedure in its pillar.
- **Read the illustration.** [`examples/ticket_workflow.py`](examples/ticket_workflow.py) walks `PAT-10-01` and `PAT-06-04` in an in-memory store. [docs/quickstart.md](docs/quickstart.md) says what that path does not do. It is not a probe.
- **Give it to an agent.** [`catalog.json`](catalog.json) carries every entry with its metadata; [`llms.txt`](llms.txt) routes a coding agent to the right file.

---

## The Twelve Pillars

| # | Pillar | Demo Trap | Recommended Default |
|---|---|---|---|
| **01** | [Agent Runtime](pillars/01-agent-runtime.md) | Raw ReAct loop breaks on `EMPTY_RESPONSE`, GZip-buffered SSE, or model protocol changes | Separate reasoning/execution planes, bypass GZip on SSE, normalize provider payloads & tool args |
| **02** | [Context & State](pillars/02-context-and-state.md) | Flat prompt dumps mix untrusted logs with policy; fixed 8K compaction clips fresh tool outputs | Context lanes with a separate untrusted lane, window-derived compaction threshold, disk spillover + byte-sliced readback |
| **03** | [Task Queue & Workers](pillars/03-task-queue-and-workers.md) | `<60s` beat tasks flood DB; pool math overflows PG; sync DB blocks `async def` | Dedicated queues, contract-tested pool ledgers and timeout inequalities, idle existence probes, graceful shutdown chain |
| **04** | [Multi-Agent Orchestration & HITL](pillars/04-scheduling-and-multi-agent.md) | Free-chat multi-agent amplifies group hallucination; `ask_human` creates approval fatigue | Isolated `TaskEnvelope`, least-privilege intersection, append-only single-writer blackboard, 15s HITL decision cards |
| **05** | [Durable Execution](pillars/05-durable-execution.md) | Reasoning state lives in RAM and vanishes on browser disconnect or worker restart | Immutable `PlanVersion -> PlanTask -> Execution -> Attempt` persisted via per-level state machines and a step journal |
| **06** | [Retry, Timeout & Idempotency](pillars/06-retry-timeout-idempotency.md) | Blind retries on `RESULT_UNKNOWN` duplicate writes; naive `tool_id` breakers kill valid runs | Intent journal + idempotency keys + read-after-write reconciliation, `(tool, args_hash)` breakers, one time & budget ledger |
| **07** | [Distributed State & Consistency](pillars/07-distributed-state-and-consistency.md) | Sync row locks held across remote `await` deadlock loops; stale retries clobber new owners | Leases + heartbeats + fencing tokens, single execution owner, local TX + Outbox/Inbox over 2PC |
| **08** | [Sandbox & Execution Env](pillars/08-sandbox-and-execution-env.md) | Per-engine MCP wrappers spawn tens of thousands of lines of glue; per-command SSH stalls; non-root bypassed by `0644` tokens | Unified profile-based sandboxes, isolation tier by trust, persistent multiplexed connections, immutable images + read-only root + dropped capabilities + egress policy |
| **09** | [Tool Infrastructure & MCP](pillars/09-tool-infrastructure-and-mcp.md) | 200 raw REST endpoints blow tool budgets; stack traces trap agents in retry loops; substring read-only checks | Tiered semantic primitives + sandbox escape hatch, onion middleware, actionable error hints, worst-case-by-default manifests |
| **10** | [Permissions, Security & Secrets](pillars/10-permissions-security-and-secrets.md) | Prompt injection exfiltrates data via internal-read + web-fetch; model-supplied `tenant_id` causes IDOR | Confused-Deputy model: server-bound identity & `SecretRef`, egress isolation on sensitive sessions, PDP/PEP + `safety_epoch` kill switch |
| **11** | [Observability & Debugging](pillars/11-observability-and-debugging.md) | Multi-agent fan-out burns 50–100× normal cost; `?? 0` masks broken telemetry | End-to-end traces + snapshots, multi-dimensional `$` / token / turn / fan-out hard caps, observable `null + reason` degradation, idle-system audit |
| **12** | [Evaluation & Replay](pillars/12-evaluation-and-replay.md) | Saturated public benchmarks hide production regressions; single metrics get gamed (Goodhart's Law); feedback poisons self-learning | Dynamic trajectory replay + human overrides, triangular metrics (efficiency × reopen/override × canary), asymmetric self-learning |

---

## Cross-Cutting Architectural Foundations

Read [Four-Plane Model & Architectural Trade-Offs](docs/four-plane-and-tradeoffs.md) for the structural rules that connect all 12 pillars:
- **Four-Plane Separation** (Control · Execution · Fact · Cognition) and write-authority boundaries
- **Object / Workflow-First** over Chat-First
- **Build Thick vs Build Thin**: across 3–6 month base-model leaps, which assets compound the most and which you must be willing to delete
- **Day-0 to Day-30 Rollout**: punch one Golden Path through first, and avoid early over-abstraction

Read the [Time & Budget Ledger](docs/time-and-budget-ledger.md) before setting any timeout, retry count, lease, or shutdown grace period. It puts the time limits and budgets from Pillars 03, 05, 06, 07 and 11 in one place and states how to compare them.

Two reference pages apply everywhere: [Entry Format and Vocabulary](docs/format.md) defines IDs, levels, evidence grades and durability tags, and the [Glossary](docs/glossary.md) gives each term one definition.

---

## Verify Repository Hygiene

```bash
make check   # structure, bilingual parity, neutrality, hygiene, generated files
make test    # unit tests for the checker, the generator, the probes and the site
make preview # static site, same files as the Pages workflow, at http://127.0.0.1:4180/
```
