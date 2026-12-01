# Pillar 12 — Evaluation, Replay & Safe Self-Learning

**Updated**: 2026-11-23
**中文**: [12-evaluation-and-replay.zh.md](12-evaluation-and-replay.zh.md)

## 1. Demo vs Production Chasm

Public static benchmarks are heavily contaminated and saturated — an agent can
score 95% on public trivia and fail on real multi-step production workflows.
Worse, optimizing any single online metric triggers **Goodhart's Law**, and
unconstrained self-learning lets attackers or fatigued operators poison system
behavior permanently.

## 2. Real Failure Modes

- **DEF-12-01 · Stronger model causes production regression**: Upgrading a base model broke
  working workflows via changed reasoning blocks, old defensive prompts
  backfiring, parallel tool calls triggering deadlocks, stricter safety
  refusals on legitimate defensive tasks, and fixed compaction thresholds
  clipping fresh tool outputs.
- **DEF-12-02 · Metric gaming**: Optimizing auto-close rate alone encourages closing real
  incidents as false positives; optimizing acceptance rate alone rewards
  approval fatigue.
- **DEF-12-03 · Feedback poisoning**: Promoting a single operator dismissal directly into a
  permanent ignore rule creates systemic blind spots.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-12-01` | — | `CHK-12-01` | `L1` | `single-system` | `durable` | — |
| `PAT-12-02` | `DEF-12-02` | `CHK-12-02` | `L2` | `single-system` | `durable` | — |
| `PAT-12-03` | — | `CHK-12-04` | `L2` | `single-system` | `durable` | — |
| `PAT-12-04` | `DEF-12-01` | `CHK-12-01` | `L2` | `single-system` | `durable` | — |
| `PAT-12-05` | `DEF-12-03` | `CHK-12-03` | `L3` | `single-system` | `durable` | `AISVS 8.3.3, 9.2.5; ASI06` |

### PAT-12-01 · Layered Evaluation Strategy

| Layer | Purpose | Limits |
|---|---|---|
| **1. Static benchmarks** | Cold-start baseline & regression floor | Rapidly contaminated; cannot teach multi-step exploration |
| **2. Dynamic trajectory replay** | Replay real multi-turn tasks, tool errors, timeouts & human overrides | Must include hard negatives (benign ops looking malicious, injected logs, timeout recovery); grades a new policy only while it stays on the recorded path |
| **3. Live Canary / ground-truth probes** | Inject harmless known-truth probes continuously in production | Exposes silent false negatives that normal queues never reveal |

- **PAT-12-02 · Triangular anti-Goodhart metrics** (never optimize one axis alone):
  1. **Efficiency**: P50/P95 wait time, human touch time, time-to-first-evidence.
  2. **Quality & honesty**: **Reopen rate** (hardest lagging check against
     sloppy closures), expert override rate by category, verified-remediation
     rate (bound to independent receipts, never prose), and unknown-coverage
     disclosure rate.
  3. **Objective ground truth**: Canary detection / recall rate (catches silent
     misses). Enforce minimum sample floors (e.g., `N >= 20`) and return `null`
     when facts are insufficient.
- **PAT-12-03 · Distinguish `pass@k` from consistency `pass^k` & maintain holdout sets**:
  Finding one lucky run (`pass@k`) does not prove reliable production execution
  (`pass^k` across repeated trials). Keep held-out tasks invisible to prompt
  tuning, grade actual final state/effects rather than transcripts alone,
  calibrate LLM judges against human labels, and never allow the patch-
  producing agent to modify its own acceptance oracle.
- **PAT-12-04 · Treat every behavioral component change as a high-risk release**: Gate
  switches to models, prompts, tool descriptions, retrieval/index config,
  memory/compaction policy, or harnesses on a fixed regression suite measuring
  completion rate, tool-error rate, refusal rate, turn count, concurrency
  errors, and cost per task (disclosing unpinnable hosted models explicitly).
- **PAT-12-05 · Asymmetric self-learning (treat learned rules like untrusted code)**:
  - Automated learning may **only tighten constraints, add context, or re-rank
    legal options** — **never** auto-expand permissions, remove HITL approvals,
    write permanent ignore allowlists, or rank an item out of human view.
  - Require multi-example consensus or independent outcome proof, shadow-mode
    hit-rate validation (e.g., 7 days), TTL decay on unpinned memories, and an
    append-only adoption ledger with one-click rollback.

## 4. Production Checklist

- [ ] **CHK-12-01** Fixed trajectory replay suite runs before every model, prompt, or harness
      upgrade.
- [ ] **CHK-12-02** Quality dashboard tracks triangular metrics (efficiency + reopen/override
      + canary probes) with explicit sample-size floors.
- [ ] **CHK-12-03** Self-learning pipeline enforces asymmetric privilege rules, shadow testing,
      TTL decay, and rollback.
- [ ] **CHK-12-04** Evaluation rubrics grade against verifiable tool/state outcomes rather
      than LLM self-praise alone.

## 5. Honest Limits (`does_not_prove`)

Replay grades a new policy only while it stays on the recorded path: once it
takes a different action, the recorded tool responses no longer apply, and the
divergent run needs a simulator, a resettable sandbox, or shadow traffic to be
graded. Offline replay also cannot capture brand-new adversary TTPs or
real-time external API outages; pair it with live Canary probes and shadow
rollouts. Asymmetric learning narrows the poisoning surface without closing
it: learned context can still steer the model, and learned constraints can
deny legitimate work.
