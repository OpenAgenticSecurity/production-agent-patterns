# Entry Format and Vocabulary

**Status**: normative for `pillars/`, `bindings/`, `probes/` and the generated catalog
**Updated**: 2026-12-01
**中文**: [format.zh.md](format.zh.md)

This repository is organized as *defect, hardening, verification*. This page
defines the entry kinds, their identifiers, and every value a metadata column
can take. `make check` enforces what is stated here.

---

## 1. Entry Kinds and Identifiers

| Kind | ID | Lives in | Says |
|---|---|---|---|
| Defect | `DEF-NN-MM` | Section 2 of pillar `NN` | What breaks in production, as it was observed |
| Pattern | `PAT-NN-MM` | Section 3 of pillar `NN` | The hardening: an invariant stated in role terms |
| Check | `CHK-NN-MM` | Section 4 of pillar `NN` | How to verify that the pattern holds |

- An ID is permanent. It is never reused and never renumbered, even when an
  entry is withdrawn.
- `NN` is the pillar number. `MM` is the order of first publication within the
  pillar.
- Both language files of a pillar carry the same IDs in the same order.

---

## 2. Pillar Structure

Every pillar has the same numbered sections, in this order:

| Section | Holds | Wording |
|---|---|---|
| 1. Demo vs Production Chasm | Why the demo approach fails | Free |
| 2. Real Failure Modes | `DEF` entries | May name the stack the defect was observed on |
| 3. Canonical Pattern & Invariants | The traceability table, then `PAT` entries | Role terms only |
| 4. Production Checklist | `CHK` entries | Role terms only |
| 5. Honest Limits (`does_not_prove`) | What the pillar does not establish | Free |

---

## 3. The Traceability Table

Section 3 of each pillar opens with one row per pattern.

| Column | Meaning | Values |
|---|---|---|
| Pattern | The pattern's ID | `PAT-NN-MM` |
| Fixes | Defects the pattern addresses, in any pillar | `DEF-…` or `—` |
| Checked by | Checks that verify it, in any pillar | `CHK-…` or `—` |
| Level | The lowest level at which the pattern is required | `L1`, `L2`, `L3` |
| Evidence | How the pattern is supported | `single-system`, `replicated`, `public`, `derived` |
| Durability | Whether it depends on current model behavior | `durable`, `model-dependent` |
| External | Related requirements in external standards | `AISVS …; ASI…` or `—` |

- Every defect is fixed by at least one pattern, and every check is referenced
  by at least one pattern. `make check` fails otherwise.
- A pattern may have `—` under *Fixes* or *Checked by*. These gaps are counted
  in the *Coverage* section of the [catalog](catalog.md) instead of being
  hidden.

---

## 4. Levels

| Level | Required |
|---|---|
| `L1` | Before the first pilot on real data, even a read-only or shadow one |
| `L2` | Before the agent causes side effects for real tenants |
| `L3` | For high autonomy, regulated workloads, or code that is hostile by assumption |

Levels are cumulative: `L2` includes `L1`. In the rollout described in
[four-plane-and-tradeoffs.md](four-plane-and-tradeoffs.md), Day 0–14 needs
`L1` and Day 15–30 needs `L2`. The names line up with the levels of OWASP
AISVS, but the assignment is this repository's own.

A level applies to the capabilities a system actually has. A pattern about
sandboxes is not required of an agent that runs no code, and a pattern about
delegation is not required of a single agent.

The number of patterns listed for a level is how many have been assigned. It
is not a claim that every concern at that level already has an entry. Read the
count in the generated catalog before treating a level as complete.

---

## 5. Evidence

| Value | Meaning |
|---|---|
| `single-system` | Observed, or in use, on the one source platform |
| `replicated` | Reported by at least three independent production systems |
| `public` | Taken from a public incident report or publication, not observed on the source platform |
| `derived` | Reasoned from other entries during review; not yet observed anywhere |

- An entry is a **candidate** until its evidence is `replicated`. Every entry
  in this repository is currently a candidate.
- A defect is `single-system` unless it carries an inline tag such as
  `evidence: public`.
- Evidence is never upgraded by implication. A passing check, a binding, or a
  citation does not change the grade; an independent report does.
- Entries are not added from a literature pass. A public report becomes an
  entry when it is written down with `evidence: public` and a pattern that
  addresses it. An external reference on an existing row means related to, and
  it does not create a new row.

---

## 6. Durability

- `durable`: holds whatever the model generation.
- `model-dependent`: works around the behavior of current models. Re-review it
  at every model upgrade and expect to delete it.

---

## 7. External References

- `AISVS` numbers refer to requirements of the OWASP AI Security Verification
  Standard 1.0.
- `ASI` numbers refer to the OWASP Top 10 for Agentic Applications 2026
  (ASI01–ASI10).

A reference means *related to*, not *satisfies*. AISVS leaves purely
operational controls out of scope, so most reliability patterns have no
reference.

---

## 8. Bindings, Checks, Probes and Illustrations

- Sections 3 and 4 of a pillar use role terms. Names of libraries, databases,
  orchestrators and their settings live in [`bindings/`](../bindings/README.md);
  `make check` rejects a registered identifier in those sections.
- A checklist item (`CHK`) is a procedure recorded in the pillar. It says what
  to observe. The item alone is not an executable test.
- A probe in [`probes/`](../probes/README.md) is an executable, dependency-free
  test of one checklist item. It reads a declared configuration and answers
  `PASS`, `FAIL` or `UNKNOWN`. `UNKNOWN` is never reported as `PASS`. The
  probes are `probes/compaction_threshold.py` (`CHK-02-01`),
  `probes/capacity_ledger.py` (`CHK-03-01`) and
  `probes/time_budget_ledger.py` (`CHK-06-01`).
- An illustration walks one local path so a reader can see the vocabulary.
  `examples/ticket_workflow.py` illustrates `PAT-10-01` and `PAT-06-04`, and
  `tests/test_ticket_workflow.py` locks that path. An illustration is not a
  probe and does not show that a deployment holds.

---

## 9. Generated Files

`catalog.json`, `docs/catalog.md` and `docs/catalog.zh.md` are generated from
the pillars and bindings by `make catalog`. Do not edit them by hand; `make
check` fails when they are stale.

---

## 10. Honest Limits (`does_not_prove`)

The format makes claims traceable. It does not make them true. The levels,
evidence grades, and external references of the existing entries were assigned
in one review round and have not been independently reviewed. Rendering the
pages to HTML does not review the entries or raise their evidence.
