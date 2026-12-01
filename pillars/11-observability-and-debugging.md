# Pillar 11 — Observability, Debugging & Cost Governance

**Updated**: 2026-11-23
**中文**: [11-observability-and-debugging.zh.md](11-observability-and-debugging.zh.md)

## 1. Demo vs Production Chasm

Unlike traditional SaaS where marginal request cost approaches zero, one
multi-agent run with fan-out, long context, and deep reasoning can cost
**50–100×** a normal request in our experience. An alert storm or stuck loop
can burn an entire monthly margin overnight — while plausible fallback values
(`?? 0`, `|| []`) hide broken telemetry until customers complain.

## 2. Real Failure Modes

- **DEF-11-01 · Silent telemetry & cost blindness**: Tracking per-step token counts without
  attributing real `$` cost per Case/tenant — or reading a `total_tokens` column
  nobody populates — makes runaway runs invisible until the provider invoice
  arrives.
- **DEF-11-02 · Alert-storm budget blowup**: Dispatching full multi-agent investigations
  for 500 identical duplicate alerts burns massive compute on redundant work.
- **DEF-11-03 · Plausible fake dashboards**: Rendering missing or failed metrics as `0`
  makes a broken connector look like "0 critical incidents".
- **DEF-11-04 · Silent degradation on provider fallback**: Silently falling back from a
  frontier model to a weaker default degrades output quality invisibly.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-11-01` | `DEF-11-01` | `CHK-11-01` `CHK-11-04` | `L1` | `single-system` | `durable` | — |
| `PAT-11-02` | `DEF-11-01` `DEF-11-02` | `CHK-11-02` | `L1` | `single-system` | `durable` | `AISVS 9.1.2; ASI08` |
| `PAT-11-03` | `DEF-11-03` `DEF-11-04` | `CHK-11-03` | `L1` | `single-system` | `durable` | — |
| `PAT-11-04` | `DEF-03-01` | `CHK-03-04` | `L2` | `single-system` | `durable` | — |

- **PAT-11-01 · End-to-end correlated traces & immutable LLM snapshots**: Propagate a
  `stable_trace_id` across API, queue, delegation chain, sub-agents, policy
  decisions, tool calls, actual effects, and sandbox runs (pin an explicit
  OpenTelemetry adapter version rather than assuming draft GenAI agent span
  conventions are stable). Store an immutable, sanitized snapshot of each
  turn's model input and output (no raw secrets) so a bad decision can be
  inspected turn by turn. Prefer decision/effect metadata over raw private
  chain-of-thought, which must never be treated as truthful audit evidence.
- **PAT-11-02 · Three-tier hard budget fence (reserved & reconciled across parallel workers)**:
  1. **Pre-LLM deterministic deduplication**: Fingerprint and coalesce alert
     storms in the data/event layer before dispatching any LLM turn (in our
     experience this blocks up to about 90% of redundant compute).
  2. **Aggregate reserved task/case budgets**: Per-worker caps are not a
     task-wide cap — reserve and reconcile max turns, tool calls, fan-out
     depth, tokens, sandbox seconds, external effects, and `$` spend against a
     shared atomic budget ledger so parallel sub-agents cannot oversubscribe it;
     fail closed if the budget store is unreachable. Time limits that bound
     the same run are in the
     [Time & Budget Ledger](../docs/time-and-budget-ledger.md).
  3. **Per-tenant daily/monthly circuit breaker**: On quota breach or storm
     mode, degrade visibly to deterministic triage/aggregation only and pause
     deep autonomous runs.
- **PAT-11-03 · Observable degradation (never fake zeros)**: Return explicit
  `{value: null, reason: "source_unavailable", coverage: "3/5"}` instead of
  `0` or `[]`, paired with a concrete remediation action.
- **PAT-11-04 · Idle-staging sanity audit**: Inspect staging database, cache, queue, and token
  metrics with **zero active users** before shipping — a system busy while idle
  will collapse under real traffic.

## 4. Production Checklist

- [ ] **CHK-11-01** Every agent execution emits correlated trace IDs, per-turn token/latency/
      error metrics, and Case/tenant `$` attribution.
- [ ] **CHK-11-02** Hard per-case and per-tenant spend circuit breakers are verified by a
      planted runaway-loop test.
- [ ] **CHK-11-03** Dashboards distinguish `0 verified`, `loading`, and `error / missing
      source` (`null + reason`).
- [ ] **CHK-11-04** Logs and traces pass automated secret-redaction tests.

## 5. Honest Limits (`does_not_prove`)

Traces and metrics tell you *what happened and what it cost*; proving whether
the agent's answer was actually *correct* requires Pillar 12.
