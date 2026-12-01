# Pillar 09 — Tool Infrastructure & MCP (Agent-Friendly ABI Design)

**Updated**: 2026-11-23
**中文**: [09-tool-infrastructure-and-mcp.zh.md](09-tool-infrastructure-and-mcp.zh.md)

## 1. Demo vs Production Chasm

Generating valid JSON for a function call is now a solved surface problem. The
real bottleneck in production is the **Tool Harness** — designing an operating-
system-grade ABI for AI agents that bounds noisy real-world APIs, guides
recovery on errors, and enforces strict capability boundaries.

## 2. Real Failure Modes

- **DEF-09-01 · Raw REST dump blowup**: Exposing 200+ fine-grained enterprise REST
  endpoints as raw MCP tools exhausts context/tool limits and degrades tool
  selection accuracy.
- **DEF-09-02 · Multi-MB dirty responses**: SIEMs, scanners, and log APIs return megabytes
  of raw noise that instantly overwhelm model context and drown real evidence.
- **DEF-09-03 · Machine stack traces cause retry loops**: Returning opaque `HTTP 422` or
  raw Python tracebacks causes the agent to retry the exact same broken call
  until hitting loop limits.
- **DEF-09-04 · Substring read-only classification bypass**: Treating any tool whose name
  contains `read`, `get`, or `check` as read-only is fragile and bypassable.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-09-01` | `DEF-09-01` | `CHK-09-05` | `L1` | `single-system` | `durable` | — |
| `PAT-09-02` | `DEF-09-02` | `CHK-09-02` | `L1` | `single-system` | `durable` | `AISVS 10.4.1, 10.4.5` |
| `PAT-09-03` | `DEF-09-03` | `CHK-09-03` | `L1` | `single-system` | `durable` | — |
| `PAT-09-04` | `DEF-09-04` | `CHK-09-01` `CHK-09-04` | `L2` | `derived` | `durable` | `AISVS 9.2.3, 9.3.3, 9.3.4, 10.4.8; ASI02, ASI04` |
| `PAT-09-05` | — | `CHK-09-04` | `L2` | `single-system` | `durable` | `ASI03` |
| `PAT-09-06` | `DEF-09-01` | `CHK-09-06` | `L1` | `single-system` | `model-dependent` | — |

### PAT-09-01 · Tiered Tool ABI (Fixed Primitives + Controlled Sandbox + Crystallization)

| Workload Pattern | Best Mechanism | Why |
|---|---|---|
| High-frequency governed reads (telemetry, lookup tables) | **Fixed semantic primitives** (e.g., 6–10 drill-down tools: source → entity → signal → count → raw sample) | Server-injected tenant scope, deterministic budgets, pagination, zero SQL/API hallucination |
| External state-changing writes & compliance SOPs | **Fixed mutating tools + deterministic playbooks** | Strict schema validation, idempotency keys, HITL approval, audit receipts |
| Long-tail ad-hoc data analysis & complex verification | **Hardened sandbox scripts** (Pillar 08) | Beats building hundreds of fragile one-off API wrappers |
| Repeated sandbox scripts across multiple tasks | **Crystallize into versioned tools / skills** | Locks in low latency, tests, and deterministic governance |

- **PAT-09-02 · Onion middleware pipeline** around every tool call:
  `Capability & Grant Check -> Scope Injection -> Rate/Budget Cap -> Execution -> Redaction & Framing -> Field Projection & Pagination -> Spillover & Byte-Slicing -> Actionable Error Hints`.
- **PAT-09-03 · Make errors actionable for the agent**: Translate failures into concrete
  next actions (e.g., on `422 budget exceeded`: *"Do not retry unchanged; narrow
  time window, reduce dataset list, or add an entity filter"*).
- **PAT-09-04 · Worst-case-by-default signed manifests**: Declare four independent
  attributes per tool in a digest-pinned capability manifest: `effect`
  (`none` / `reversible` / `externally_reversible` / `irreversible`),
  `reads_sensitivity` (the highest data class the tool can return), `egress`
  (`none` / `allowlisted` / `open`), and `returns_untrusted` (whether results
  can carry attacker-controlled content). An undeclared attribute takes its
  most restrictive value. A single `read_only` flag is not enough: a tool with
  `effect: none` and `egress: open` is still an exfiltration channel
  (Pillar 10). Fail closed on MCP tool-catalog rug-pull or schema drift.
- **PAT-09-05 · Protocol-specific MCP/A2A authorization**: Apply HTTP MCP OAuth audience /
  resource binding and strictly forbid upstream token passthrough (never assume
  HTTP OAuth models apply unchanged to local stdio tools, which depend on OS
  and sandbox boundaries). Authenticated agent cards identify a peer — they
  never grant execution permission on their own.
- **PAT-09-06 · Hard tool-surface caps**: Bound the number of exposed tools and total
  schema bytes, and load specialized tool groups on demand. A provider's hard
  limit (e.g., 128 tools) is only a ceiling; set the working cap from your own
  measurement of tool-selection accuracy against tool count.

## 4. Production Checklist

- [ ] **CHK-09-01** Tool risk attributes (`effect`, `reads_sensitivity`, `egress`,
      `returns_untrusted`) come from an explicit signed manifest, never
      tool-name substring matching, and an undeclared attribute defaults to its
      most restrictive value.
- [ ] **CHK-09-02** Every tool enforces pagination, size caps, redaction, and spillover
      references without dropping evidence IDs.
- [ ] **CHK-09-03** Common `4xx`/`429`/`timeout` errors return actionable recovery hints.
- [ ] **CHK-09-04** MCP server tool digests are verified on connect (fail closed on drift),
      and HTTP MCP tests reject wrong-audience tokens and token passthrough.
- [ ] **CHK-09-05** The tool catalog records the tier of every exposed tool; a
      test fails on a tool with no tier and on a raw upstream endpoint exposed
      directly.
- [ ] **CHK-09-06** A start-up check fails when the number of exposed tools or
      the total schema bytes exceeds the configured cap, and an evaluation
      records tool-selection accuracy at that cap.

## 5. Honest Limits (`does_not_prove`)

A clean tool ABI improves reliability and containment; preventing malicious
prompt-driven invocation still requires Pillar 10.
