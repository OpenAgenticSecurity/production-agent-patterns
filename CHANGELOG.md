# Changelog

Entry IDs (`DEF-…`, `PAT-…`, `CHK-…`) are permanent across versions. A change
that withdraws or rewrites an entry is listed here under its ID.

## Unreleased

### Added

- `docs/companions.md`: which repository answers which question.
- A static project site. `make preview` serves the same files the Pages
  workflow publishes. Markdown is rendered to HTML; the pillars stay the
  source of truth.
- `docs/quickstart.md` and `examples/ticket_workflow.py`, an illustration of
  `PAT-10-01` and `PAT-06-04`. The illustration is not a probe. The catalog's
  section 4 lists patterns that have no observed defect, and the format now
  separates a checklist item, a probe, and an illustration.
- Stable IDs for every defect, pattern and check: 45 `DEF`, 72 `PAT` and 73
  `CHK` entries across the 12 pillars, in both languages.
- 23 of those checks were written in review for patterns that had none:
  `CHK-02-06`, `CHK-02-07`, `CHK-03-05` to `CHK-03-07`, `CHK-05-05` to
  `CHK-05-08`, `CHK-06-05` to `CHK-06-07`, `CHK-07-05` to `CHK-07-07`,
  `CHK-08-06` to `CHK-08-09`, `CHK-09-05`, `CHK-09-06`, `CHK-10-05` and
  `CHK-10-06`. They say how to verify the pattern; they are not a record of
  tests that exist on the source platform.
- A traceability table at the top of section 3 of every pillar, linking each
  pattern to the defects it fixes and the checks that verify it, with a level,
  an evidence grade, a durability tag and external references.
- `docs/format.md`: the normative entry format, levels, evidence grades and
  durability tags.
- `docs/glossary.md`: one definition per term.
- `docs/time-and-budget-ledger.md`: one place for every time limit and budget.
- `docs/catalog.md` and `catalog.json`, generated from the pillars: a
  defect-first index, patterns by level, and coverage counts.
- `bindings/`: Celery, SQLAlchemy, PostgreSQL, Kubernetes, Docker, OpenSSH and
  Python bindings, with defaults verified where the library was available.
- `probes/`: executable checks for `CHK-02-01`, `CHK-03-01` and `CHK-06-01`.
- A pillar-to-plane mapping in `docs/four-plane-and-tradeoffs.md`.
- `CONTRIBUTING.md`, `SECURITY.md`, `llms.txt`, a CI workflow, and unit tests
  for the checker, the generator and the probes.
- New patterns stated for defects and checks that had none: `PAT-03-06` (no
  blocking I/O on the event loop) and `PAT-07-07` (no lock or transaction
  across a remote call).

### Changed

- The repository is positioned as productionizing self-hosted agent runtimes:
  defects, hardening, checks. `README.md` states scope and evidence.
- Sections 3 and 4 of every pillar are written in role terms. Library and
  platform identifiers moved to `bindings/`.
- 16 specification defects found in review were fixed, among them the
  per-level state machines in pillar 05, the clamped compaction threshold in
  pillar 02, and the four manifest attributes in pillar 09.
- `make check` now enforces pillar structure, entry integrity, bilingual
  parity including numbers, kernel neutrality, and generated-file freshness.
  It scans files known to Git instead of the whole directory tree, and no
  longer fails on binary files.
- `docs/architecture/STATUS.md` reports presence, hygiene, independent review
  and field evidence separately.

## Initial Draft — 2026-11-22

- 12 pillars and the four-plane note, as a local draft without a version number.
