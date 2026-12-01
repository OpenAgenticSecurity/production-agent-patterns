# Pillar 01 — Agent Runtime (Loop, Tool Calling, Streaming & Session)

**Updated**: 2026-11-23
**中文**: [01-agent-runtime.zh.md](01-agent-runtime.zh.md)

## 1. Demo vs Production Chasm

A 40-line `while True` loop calling an LLM API works in a notebook. In
production, provider protocols shift across releases (`thinking`,
`redacted_thinking`, `thinking_signatures`), streaming endpoints stall behind
HTTP compression, and unclosed async SDK clients crash workers hours later.

## 2. Real Failure Modes

- **DEF-01-01 · Silent `EMPTY_RESPONSE` stalls**: Reasoning models consume an entire turn's
  output budget inside private `thinking` blocks and emit neither visible text
  nor a tool call, terminating runs prematurely.
- **DEF-01-02 · SSE stalled by GZip middleware**: Global HTTP compression buffers
  `text/event-stream` chunks until flush thresholds are met, freezing live UI
  streams.
- **DEF-01-03 · Protocol drift on model upgrades**: Unnormalized provider responses (new
  `finish_reason` values, case-drifted tool markers such as `ASK_HUMAN` vs
  `ask_human`, or mismatched SDK auth headers) break multi-turn sessions.
- **DEF-01-04 · Leaked async clients**: Creating a new `httpx.AsyncClient` / LLM SDK client
  per turn without explicit teardown causes `RuntimeError: Event loop is closed`
  under sustained worker load.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-01-01` | — | `CHK-01-03` | `L1` | `single-system` | `durable` | — |
| `PAT-01-02` | `DEF-01-03` | `CHK-01-02` | `L1` | `single-system` | `durable` | — |
| `PAT-01-03` | `DEF-01-01` | `CHK-01-02` | `L1` | `single-system` | `model-dependent` | — |
| `PAT-01-04` | `DEF-01-02` | `CHK-01-01` | `L1` | `single-system` | `durable` | — |
| `PAT-01-05` | `DEF-01-04` | `CHK-01-04` | `L1` | `single-system` | `durable` | — |

```text
Session Input -> Canonical Turn State -> Provider Adapter (normalized IR)
  -> Structured Tool/Action Proposal -> Policy & Argument Validator
  -> Deterministic Executor -> Normalized Observation -> Event Stream (SSE)
```

- **PAT-01-01 · Separate reasoning from execution**: Keep model calls purely advisory;
  route every tool invocation through deterministic schema validation and a
  separate execution boundary.
- **PAT-01-02 · Normalize provider differences in one thin adapter**: Translate provider
  reasoning blocks, stop reasons, auth headers, and tool-call envelopes into a
  single internal turn representation; normalize case-sensitive control tokens
  deterministically against the closed tool registry.
- **PAT-01-03 · Handle `EMPTY_RESPONSE` explicitly**: Detect turns with zero visible output
  and zero tool calls; apply bounded recovery retry with explicit guidance
  before marking the turn failed.
- **PAT-01-04 · Response-type-aware streaming**: Bypass buffering compression middleware
  whenever `Content-Type` is `text/event-stream`; emit typed lifecycle events
  (`thought -> action -> observation -> final_answer | paused | failed`).
- **PAT-01-05 · Explicit client lifespans**: Every LLM, HTTP, DB, and cache client has a
  single owner whose scope closes it: a lexical scope or the application
  lifespan.

## 4. Production Checklist

- [ ] **CHK-01-01** Streaming SSE endpoints explicitly bypass GZip/buffering middleware.
- [ ] **CHK-01-02** Provider upgrades pass a fixed multi-turn protocol test (including
      reasoning blocks, `EMPTY_RESPONSE`, and parallel tool calls).
- [ ] **CHK-01-03** Tool arguments are validated against closed schemas (bounded JSON depth,
      bounded node count, no external `$ref`, linear-time regexes).
- [ ] **CHK-01-04** Tests fail on any leaked-client warning raised by the runtime.

## 5. Honest Limits (`does_not_prove`)

A clean runtime loop guarantees transport and lifecycle hygiene; it does not
prevent bad tool selection, prompt injection, or runaway cost without Pillars
02, 06, 10, and 11.
