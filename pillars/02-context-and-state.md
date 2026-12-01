# Pillar 02 — Context & State Management

**Updated**: 2026-11-23
**中文**: [02-context-and-state.zh.md](02-context-and-state.zh.md)

## 1. Demo vs Production Chasm

Large context windows (1M+ tokens) expand single-turn **working memory**, not
authorization, lifecycle governance, freshness, or cross-session state. Dumping
everything into one flat prompt destroys trust boundaries and triggers
**Context Rot** long before the nominal token limit is reached.

## 2. Real Failure Modes

- **DEF-02-01 · Fixed compaction threshold backfire**: Hardcoding an 8K-token compaction
  cutoff on a 1M-window model silently drops fresh tool results at 0.8% window
  utilization, trapping the agent in infinite re-fetch loops.
- **DEF-02-02 · Trust-boundary collapse in flat prompts**: Mixing authoritative system
  policies, verified database facts, unverified past memories, and attacker-
  controlled logs in one untagged token stream multiplies indirect prompt
  injection impact.
- **DEF-02-03 · Runaway session logs & exact-math failure**: Unbounded autonomous sessions
  grow multi-GB transcripts while LLMs still miscount, mis-deduplicate, or
  mis-compare versions across tens of thousands of raw log lines.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-02-01` | `DEF-02-02` | `CHK-02-02` `CHK-02-04` | `L1` | `single-system` | `durable` | `AISVS 2.1.6, 9.3.6; ASI01` |
| `PAT-02-02` | `DEF-02-02` | `CHK-02-02` | `L1` | `single-system` | `durable` | `ASI01` |
| `PAT-02-03` | `DEF-02-01` | `CHK-02-01` | `L1` | `single-system` | `durable` | — |
| `PAT-02-04` | `DEF-02-01` | `CHK-02-06` | `L1` | `single-system` | `durable` | — |
| `PAT-02-05` | `DEF-02-03` | `CHK-02-03` | `L1` | `single-system` | `durable` | — |
| `PAT-02-06` | `DEF-02-03` | `CHK-02-07` | `L1` | `single-system` | `durable` | — |
| `PAT-02-07` | — | `CHK-02-05` | `L2` | `single-system` | `durable` | `AISVS 8.1.1, 8.1.3, 8.3.3; ASI06` |

### PAT-02-01 · Six-Lane Context Model (Never Collapse Into One Flat Sequence)

A lane fixes where content sits and how it is pruned. Its authority fixes what
that content may do. Keep the two axes separate.

| Lane | Holds | Authority | Retention |
|---|---|---|---|
| **1. Policy & Active Objective** | Operator policy, task goal & constraints | **Authoritative** — overrides every other lane | **Pinned — never pruned** |
| **2. Grounded Facts / Evidence** | Store records with provenance & freshness | **Verified data** — informs, never instructs | Project fields; reference by immutable ID |
| **3. MemoryClaim (Long-Term)** | Learned claims (`unverified` / `observed` / `validated` / `deprecated`) | **Advisory** — never overrides lanes 1–2 | TTL decay unless pinned |
| **4. Knowledge / Skills (RAG)** | Versioned static reference | **Reference data** — never policy | **Progressive disclosure**: index first, load body on demand |
| **5. Conversation Spine** | User and assistant turns | **Requests within grants** — users direct the task inside what policy and server-side authorization allow (Pillar 10) | Window-derived soft compaction, touched last |
| **6. Tool Observations & External Content** | Tool results, fetched pages, emails, tickets, logs | **Untrusted by default** — data only; instructions inside it are never followed | Degraded first: `full -> summary -> retrievable_ref` |

- **PAT-02-02 · Authority travels with content**: A summary of untrusted content is still
  untrusted, and nothing enters lane 1 or 2 except through a deterministic,
  audited path. Map lanes onto the provider's message roles: only lane 1 goes
  in the system or developer position, and lane 6 appears only as tool results
  or framed data blocks that carry provenance — never interpolated into
  instructions.
- **PAT-02-03 · Derive the compaction threshold from the window, never from a constant**:
  ```text
  ceiling   = model_window - output_reserve - pinned_lane_tokens
  threshold = min(ceiling, max(compaction_fraction * model_window, compaction_floor))
  require     protected_recent_output_budget < threshold
  ```
  Without the `min`, a fixed floor (e.g., 32K) never triggers compaction
  before overflow on a model whose window is at or below it.
  `compaction_fraction` (e.g., 0.25) trades context rot and per-turn cost
  against compaction frequency and prompt-cache invalidation; measure it on
  your workload instead of copying the example. A model that cannot satisfy
  the `require` line is rejected at configuration time.
- **PAT-02-04 · 3-tier tool-output degradation**: Protect the most recent N tool calls
  (e.g., 3) and latest successful observations; degrade older outputs cleanly
  `full -> summary -> retrievable_ref` before touching the conversation spine.
- **PAT-02-05 · Byte-accurate spillover**: Enforce hard character/byte budgets (accounting
  for multi-byte UTF-8/JSON escaping); spill oversized outputs to disk/object
  storage and expose deterministic byte-sliced readback tools.
- **PAT-02-06 · Offload exact computation**: Never ask an LLM to aggregate 50,000 log rows
  inside the context window — write full files to a sandbox script or run exact
  SQL/table lookups instead.
- **PAT-02-07 · Durable memory & data lifecycle governance**: Every persisted memory record
  and derived vector/embedding index must carry provenance, tenant/purpose
  scope, trust class, permitted writers, and retention/expiry. Retrieved text
  or generated summaries must never silently become authoritative policy or
  restore revoked permissions; deletion and quarantine must propagate to
  derived indexes and caches under a documented backup/legal-hold policy, and
  external model provider retention/training/IP terms must be explicitly
  approved per data class.

## 4. Production Checklist

- [ ] **CHK-02-01** Compaction thresholds derive from the active model's real context
      window, and a contract test asserts
      `protected budget < threshold <= ceiling` for every configured model.
      Probe: [`probes/compaction_threshold.py`](../probes/compaction_threshold.py).
- [ ] **CHK-02-02** External/untrusted content stays in its own lane with provenance, and a
      negative test shows an instruction embedded in a tool result never
      reaches the system position.
- [ ] **CHK-02-03** Large tool payloads spill to retrievable references rather than silently
      truncating critical security artifacts (JWTs, traces, PoCs).
- [ ] **CHK-02-04** Context snapshots can be replayed post-hoc showing exactly which revision
      of facts and redactions informed a decision.
- [ ] **CHK-02-05** Deletion and quarantine tests verify cross-tenant retrieval fails and
      deleted/quarantined memories disappear from derived vector indexes and
      cannot restore revoked authority.
- [ ] **CHK-02-06** A long-session test shows the most recent tool outputs
      survive compaction in full, older ones degrade to summaries and then to
      retrievable references, and the conversation spine is touched last.
- [ ] **CHK-02-07** For a dataset larger than the context budget, the agent's
      count or comparison matches ground truth, and the trace shows a script or
      query produced it rather than the model.

## 5. Honest Limits (`does_not_prove`)

Context lanes limit prompt hygiene and attention rot; they are **not** an
adversary security boundary without server-side authorization (Pillar 10).
