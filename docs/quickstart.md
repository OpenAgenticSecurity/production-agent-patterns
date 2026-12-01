# Quickstart

**English** | [中文](quickstart.zh.md)

Run a local ticket workflow with Python and its standard library. It uses an in-memory database and makes no network calls.

```bash
python3 examples/ticket_workflow.py
```

```text
Unauthorized: DENIED
Lost reply: RESULT_UNKNOWN
Independent read: FOUND
Same request again: ALREADY_APPLIED
Tickets written: 1
```

| What happened | What to reuse |
|---|---|
| The caller could not write outside the incident scope. | Bind actor and scope on the server. See [PAT-10-01](../pillars/10-permissions-security-and-secrets.md). |
| The write committed, but the caller lost the result. | Keep the outcome unknown until an independent read confirms the receipt. See [PAT-06-04](../pillars/06-retry-timeout-idempotency.md). |
| The same request returned the existing result. | Bind the request key to actor and intent. Reject a payload change under the same key. See [CHK-06-02](../pillars/06-retry-timeout-idempotency.md#CHK-06-02) and [CHK-06-04](../pillars/06-retry-timeout-idempotency.md#CHK-06-04). |

The [example](../examples/ticket_workflow.py) is an illustration of the two patterns above. It is not a probe and not a checklist item. It drops the reply after the row commits, and it does not record an intent before the write. A production adapter still records that intent first, protects receipt lookup, and is tested against the target system's own retry and authorization behavior. [`tests/test_ticket_workflow.py`](https://github.com/OpenAgenticSecurity/production-agent-patterns/blob/main/tests/test_ticket_workflow.py) locks this path.

Declared configuration is checked with a probe:

```bash
python3 probes/compaction_threshold.py probes/examples/compaction_threshold.pass.json
python3 probes/capacity_ledger.py probes/examples/capacity_ledger.pass.json
python3 probes/time_budget_ledger.py probes/examples/time_budget_ledger.pass.json
```

Next, [find your failure in the catalog](catalog.md) or [run a configuration probe](../probes/README.md).

## Apply the pattern to your project

Pick one existing side effect, such as creating a ticket, sending a notification, or submitting a job. Record the result in your project's PR or runbook.

- **Locate the failure.** Identify the caller, the write boundary, and the receipt source. Pick the matching DEF, PAT, and CHK from the catalog and state what the caller knows after a timeout.
- **Reproduce the failure.** In a test environment, drop the reply after the write commits. Record the caller-visible state and count actual writes after retrying the same request.
- **Apply the hardening.** Bind actor, scope, and request key on the server and record the intent. Keep a lost reply as RESULT_UNKNOWN and reconcile through a separately authorized read. Retry with the same key and check that the side effect occurs once.
- **Record evidence and limits.** Put the failure condition, entry IDs, test command, observed result, and uncovered conditions in the PR. Mark behavior as passing only after checking it against your adapter.

## Choose the next check by project risk

Keep using the same business operation as you introduce the next risk. Use the [adoption levels](format.md) to decide how broadly to apply the checks.

| Trigger | What to test in your project | Evidence to capture | Reference check |
|---|---|---|---|
| Duplicate requests or an uncertain write | Drop a committed write’s reply, then retry with the same request key. | One business record is added, and the outcome stays unknown until reconciled. | [CHK-06-04](../pillars/06-retry-timeout-idempotency.md#CHK-06-04) |
| Work crosses workers or restarts | Restart the worker after a write and before the next step. | Check where execution resumes and that any uncertain write is reconciled first. | [CHK-05-04](../pillars/05-durable-execution.md#CHK-05-04) |
| A real tenant starts incurring costs | Trigger an over-budget loop using a test configuration. | Capture the trace showing the stop and the cost attribution. | [CHK-11-02](../pillars/11-observability-and-debugging.md#CHK-11-02) |
| A model, prompt, or harness is changing | Replay the same fixed trajectories before and after the upgrade. | Compare tool and state outcomes, and record regressions and the release decision. | [CHK-12-01](../pillars/12-evaluation-and-replay.md#CHK-12-01) |

## Preview the project site

```bash
make preview
```

Open `http://127.0.0.1:4180/`. The preview uses the same static files as the GitHub Pages workflow.
