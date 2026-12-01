# Architecture & Content Reality Status

**Updated**: 2026-12-01

`make check` and `make test` on the date above: **PASS**.

## What Each Column Means

| Column | Meaning | Values |
|---|---|---|
| Present | The files exist at the listed paths | `YES` / `NO` |
| Hygiene | Covered by `make check` (see the limits below) | `CHECKED` / `NOT_COVERED` |
| Independent review | A technical review by a person other than the author is recorded | `DONE` / `NOT_RUN` |
| Field evidence | Where the content has been observed to hold | `SINGLE_SYSTEM` / `REPLICATED` / `NONE` / `NOT_APPLICABLE` |

A status is never upgraded by implication: `CHECKED` hygiene says nothing about
review or evidence, and `NOT_RUN` is never shown as done.

## Status

| Area | Paths | Present | Hygiene | Independent review | Field evidence |
|---|---|---|---|---|---|
| Repository overview (EN/ZH) | `README.md`, `README.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| Entry format and glossary (EN/ZH) | `docs/format.md`, `docs/glossary.md` and their `*.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| Cross-cutting foundations (EN/ZH) | `docs/four-plane-and-tradeoffs.md`, `docs/four-plane-and-tradeoffs.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `SINGLE_SYSTEM` |
| Time & budget ledger (EN/ZH) | `docs/time-and-budget-ledger.md`, `docs/time-and-budget-ledger.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `NONE` |
| Pillars 01–12 (EN/ZH) | `pillars/01-*.md` .. `pillars/12-*.md` and matching `*.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `SINGLE_SYSTEM` |
| Generated catalog | `catalog.json`, `docs/catalog.md`, `docs/catalog.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| Stack bindings | `bindings/*.md` | `YES` | `CHECKED` | `NOT_RUN` | `SINGLE_SYSTEM` |
| Executable probes | `probes/*.py`, `probes/examples/` | `YES` | `CHECKED` | `NOT_RUN` | `NONE` |
| Checker, generator and their tests | `scripts/`, `tests/`, `Makefile` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| CI workflow | `.github/workflows/check.yml` | `YES` | `CHECKED` | `NOT_RUN` | `NONE` |
| Quickstart (EN/ZH) | `docs/quickstart.md`, `docs/quickstart.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| Illustration | `examples/ticket_workflow.py`, `tests/test_ticket_workflow.py` | `YES` | `CHECKED` | `NOT_RUN` | `NONE` |
| Companion split (EN/ZH) | `docs/companions.md`, `docs/companions.zh.md` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| Project site | `site/`, `scripts/render_site.py` | `YES` | `CHECKED` | `NOT_RUN` | `NOT_APPLICABLE` |
| Pages workflow | `.github/workflows/pages.yml` | `YES` | `CHECKED` | `NOT_RUN` | `NONE` |

- Entry counts, patterns without a check, and the evidence breakdown are in the
  *Coverage* section of [docs/catalog.md](../catalog.md). They are generated,
  so they are not repeated here.
- No entry is `replicated`. Every defect, pattern and check is a candidate in
  the sense of [docs/format.md](../format.md).
- Levels, evidence grades, durability tags and external references were
  assigned in one pass and have not been reviewed by anyone else.
- Some checks were written in review for patterns that had none; they are
  listed in `CHANGELOG.md`. They say how to verify the pattern and are not a
  record of tests that exist on the source platform.
- A workflow run, a rendered page, or a passing probe is not an independent
  review. That column stays `NOT_RUN` until a person other than the author
  records one.
- Heavier runtime code belongs in other repositories. Code there does not
  change an evidence grade here.
- Entries are not added from a literature survey. An external reference on a
  row means related to. It does not add a row, and it does not raise the grade.

## What `make check` and `make test` Do Not Prove (`does_not_prove`)

`make check` verifies that required files exist; that every pillar has the five
numbered sections in both languages; that every `DEF`, `PAT` and `CHK` ID is
unique and well-formed, every defect is fixed by a pattern, and every check is
referenced by one; that both languages carry the same IDs, traceability
tables, code fences, structure and numbers; that sections 3 and 4 of a pillar
contain no identifier registered by a stack binding; that relative links
resolve; that the generated catalog is fresh; and checks for host paths,
secret-shaped strings, and placeholders. A private release check can also pass
a newline-delimited list of literal terms in `PAP_PRIVATE_TERMS`.

`make test` runs the unit tests of the checker, the generator and the probes,
including every shipped probe example.

Neither verifies that a pattern is correct, that the two languages mean the
same thing beyond structure and numbers, that a level, evidence grade or
external reference is right, that a binding matches any deployment, or that
any pattern holds outside the platform it was observed on. The secret patterns and optional term list cover only the values they match. `make test`
also builds the project site from the Markdown. A rendered page is the same
text in another format. It does not review an entry or raise its evidence.
