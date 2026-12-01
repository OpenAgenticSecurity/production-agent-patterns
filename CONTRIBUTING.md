# Contributing

This repository records what breaks when agent runtimes go to production, the
hardening that addresses each defect, and the checks that show the hardening
holds. The format is defined in [docs/format.md](docs/format.md); read it
before changing a pillar.

## What Makes a Good Contribution

- **A defect you observed.** Say what broke and how you noticed. A defect taken
  from a public report is welcome too; tag it `evidence: public`.
- **An independent report for an existing entry.** Three independent production
  systems move an entry from `single-system` to `replicated`. This is the most
  valuable contribution the catalog can receive.
- **A stack binding.** Map an existing pattern to your stack, name the default
  that violates it, and give a way to check it. See
  [bindings/README.md](bindings/README.md).
- **A probe.** Turn a check into a dependency-free executable test with a
  passing, a failing and an unknown example. See [probes/README.md](probes/README.md).
- **A correction.** If an invariant is wrong, incomplete, or contradicts
  another pillar, say so and show the case.

An illustration is not a contribution in place of a defect, a probe, or a
correction. Do not add a pattern because a standard or a paper mentions the
topic. A public report is filed as `evidence: public`, with a pattern that
addresses it. A literature list does not create entries.

## Core Rules

1. **IDs are permanent.** Add new entries at the end of their section. Never
   reuse or renumber an ID.
2. **Every defect needs a pattern, and every check needs a pattern that
   references it.** Add the row to the traceability table in the same change.
3. **Sections 3 and 4 of a pillar use role terms.** Library, database and
   orchestrator names go in `bindings/`.
4. **Both languages change together.** A pillar and its `.zh.md` file carry the
   same IDs, the same table, the same code fences and the same numbers.
5. **Evidence is never upgraded by implication.** A new entry reasoned from
   other entries is `derived`. Do not mark anything `replicated` without three
   independent reports linked in the change.
6. **Defaults come with their trade-off.** Do not call a default optimal, and
   present an uncited number as an observation or an estimate.
7. **Nothing internal.** No internal project names, host paths, credentials or
   customer data, in text or in examples.

## Before You Send a Change

```bash
make catalog   # regenerate catalog.json and docs/catalog*.md
make check     # structure, bilingual parity, neutrality, hygiene, freshness
make test      # unit tests for the checker, the generator, the probes and the site
make preview   # read the rendered site at http://127.0.0.1:4180/
```

Paste the output of `make check` and `make test` into the change description.
A change to `scripts/` or `probes/` needs a test that fails without it.

## Review

A maintainer reviews every change. Review of an entry asks four questions:
what breaks, how would someone notice, what does the hardening cost, and what
does the check not prove.
