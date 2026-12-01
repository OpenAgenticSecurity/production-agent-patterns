# Binding: Celery

**Slot**: queue and worker runtime
**Evidence**: single-system
**Verified**: defaults read by introspection on 2026-11-23 from celery 5.6.3 and kombu 5.6.2
**Identifiers**: `Celery`, `SoftTimeLimitExceeded`, `ignore_result`, `task_ignore_result`, `task_time_limit`, `task_soft_time_limit`, `visibility_timeout`, `broker_transport_options`, `acks_late`, `task_acks_late`, `max_tasks_per_child`, `max_memory_per_child`, `worker_max_tasks_per_child`, `worker_max_memory_per_child`, `task_routes`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-06-01` | `redelivery_deadline` | `broker_transport_options["visibility_timeout"]` on the Redis and SQS transports | The Redis transport defaults to 3600 seconds (verified). With `acks_late`, a task that runs longer is redelivered; a task scheduled further ahead than this is redelivered regardless (documented) | Read the deployed transport options and run [`probes/time_budget_ledger.py`](../probes/time_budget_ledger.py) |
| `PAT-06-01` | `task_hard_limit`, `task_soft_limit` | `task_time_limit`, `task_soft_time_limit` | Both default to unset, so a task has no limit at all (verified) | Read the deployed settings |
| `PAT-06-07` | soft-timeout signal | `SoftTimeLimitExceeded` | A broad `except Exception` swallows it and cleanup never runs before the hard kill (`DEF-06-03`) | Search for handlers that catch it without re-raising |
| `PAT-03-04` | no result record for an idle run | `ignore_result=True` on sub-minute periodic tasks | `task_ignore_result` defaults to false, so every run writes a result row (verified) | Unit test on the task options (`CHK-03-02`) |
| `PAT-03-05` | recycle workers | `worker_max_tasks_per_child`, `worker_max_memory_per_child` | Both default to unset, so workers are never recycled (verified) | Read the worker settings |
| `PAT-03-01` | dedicated workload queues | `task_routes` plus one worker pool per queue | A single default queue serves every workload (documented) | Inspect the routes and the worker start commands |
