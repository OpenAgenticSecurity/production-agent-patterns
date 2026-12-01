# Binding: Kubernetes

**Slot**: deployment platform
**Evidence**: single-system
**Verified**: nothing re-verified here; every default below is documented behavior
**Identifiers**: `Kubernetes`, `startupProbe`, `livenessProbe`, `readinessProbe`, `terminationGracePeriodSeconds`, `preStop`, `tini`, `automountServiceAccountToken`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-03-03` | startup, liveness and readiness probes | `startupProbe`, `livenessProbe`, `readinessProbe` | A liveness probe that pings the database restarts healthy pods during a database blip | Review the pod spec |
| `PAT-03-03` | `termination_grace`, `pre_stop` | `terminationGracePeriodSeconds` and the `preStop` hook | The grace period defaults to 30 seconds, after which the worker is killed in the middle of a task (`DEF-03-03`) | Run [`probes/time_budget_ledger.py`](../probes/time_budget_ledger.py) with the deployed values |
| `PAT-03-03` | termination signal reaches the server process | an exec-form entrypoint, or `tini` as PID 1 | A shell-form entrypoint keeps `SIGTERM` in the shell and the server only ever sees `SIGKILL` | Send `SIGTERM` in staging and read the shutdown log |
| `PAT-08-02` | no credential within reach of the agent UID | `automountServiceAccountToken: false` on sandbox pods | The token is mounted by default; on the source platform it was world-readable (`DEF-08-03`) | Negative test that reads the token path as the agent UID (`CHK-08-03`) |
