# Probes

A probe is an executable check for one `CHK` entry. You point it at your own
configuration and it answers `PASS`, `FAIL` or `UNKNOWN` for each rule.

An illustration such as [`examples/ticket_workflow.py`](../examples/ticket_workflow.py)
is not a probe. It walks one local path. Its unit test locks that path and
does not read a deployment's configuration.

| Probe | Check | What it asserts |
|---|---|---|
| [`time_budget_ledger.py`](time_budget_ledger.py) | `CHK-06-01` | Rules R1, R3 and R4 of the [Time & Budget Ledger](../docs/time-and-budget-ledger.md): the per-attempt chain, cleanup reserve, lease and heartbeat, shutdown grace, and every scope budget against the sum of its calls with retries |
| [`capacity_ledger.py`](capacity_ledger.py) | `CHK-03-01` | The cross-process database connection ledger, including the rollout factor |
| [`compaction_threshold.py`](compaction_threshold.py) | `CHK-02-01` | A compaction threshold derived from each model's window, clamped to what the window can hold |

## Use

```bash
python3 probes/time_budget_ledger.py probes/examples/time_budget_ledger.pass.json
```

Copy an example such as [the time budget ledger](examples/time_budget_ledger.pass.json), replace the values with the ones
your deployment actually uses, and run the probe in CI.

| Exit status | Meaning |
|---|---|
| `0` | Every rule passes |
| `1` | At least one rule fails |
| `2` | No rule fails, but at least one could not be evaluated |

## Rules for Probes

- **`UNKNOWN` is never `PASS`.** A missing or non-numeric value makes the rule
  `UNKNOWN` and the exit status non-zero.
- **Standard library only, one file each.** A probe can be copied into another
  repository without bringing anything else along.
- **Every probe ships a passing, a failing and an unknown example**, and
  `make test` runs all of them.
- **A probe states what it does not prove** in its module docstring.

## Add a Probe

1. Pick a `CHK` whose predicate can be decided from declared values.
2. Add `probes/<name>.py`, standard library only, plus a passing, a failing and an unknown example under `probes/examples/`.
3. Link the probe from that `CHK` in both languages, and add a test that runs the three examples.
4. State what the probe does not prove in its module docstring.

A probe that needs a running system, a network call, or a secret does not belong in this directory.

## Honest Limits (`does_not_prove`)

Only a few checks have a probe; the rest are verified by hand. The *Coverage*
section of the [catalog](../docs/catalog.md) has the current count.
A probe reads declared values. It does not observe the running system, so a
configuration file that does not match the deployment passes just as easily.
