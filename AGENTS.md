# AGENTS.md — OpenAgenticSecurity/production-agent-patterns

<!-- Baseline adapted from OpenAgenticSecurity/agentic-sdlc@v0.2.0 (Profile L0-solo) -->
<!-- Non-authoritative projection: prose cannot waive tests, scope, or branch protection. -->

## Scope

This repository owns the 12-pillar reference for productionizing self-hosted
AI agent runtimes: the defects that break them, the hardening that addresses
each one, and the checks that show the hardening holds. It is the companion
repository to `OpenAgenticSecurity/agentic-sdlc`.

## Core Operating Rules

- Keep every pattern **anonymized** — never commit internal project codenames,
  personal paths (`/Users/<name>`), secrets, credentials, or customer data.
- Follow [docs/format.md](docs/format.md). Every defect, pattern and check has
  a permanent `DEF` / `PAT` / `CHK` ID: never reuse or renumber one, and add or
  update the traceability row in the same change.
- State invariants in **vendor-neutral, language-neutral role terms**.
  Sections 3 and 4 of a pillar must not contain an identifier registered by a
  stack binding; stack names belong in `bindings/`.
- Present defaults as recommendations with their trade-offs, and present
  uncited numbers as single-system observations or estimates — never as
  optima or industry statistics.
- Never upgrade evidence by implication. An entry reasoned from other entries
  is `derived`; `replicated` needs three independent reports.
- Keep both languages aligned: `README.md`, every `pillars/*.md` and every
  `docs/*.md` has a `.zh.md` mirror with the same IDs, tables, code fences and
  numbers. `bindings/`, `probes/`, `docs/architecture/` and the root governance
  files are English-only.
- Do not edit `catalog.json` or `docs/catalog*.md` by hand; run `make catalog`.
- Every pillar must state concrete failure modes, canonical engineering
  invariants, a minimal verification checklist, and explicit `does_not_prove`
  limits.
- Never collapse `NOT_RUN`, `UNKNOWN`, or `RESULT_UNKNOWN` into `PASS`.
- Changes to `scripts/` or `probes/` are test-first: add a failing test under
  `tests/` before the code.
- Run `make check` and `make test` before claiming any change is complete.

## Verification

```bash
make catalog && make check && make test
```
