# The Twelve Pillars of Production Agent Engineering

**Updated**: 2026-11-23
**Chinese**: [README.zh.md](README.zh.md)

Each pillar follows the same structure: **Demo-vs-Production Chasm → Real
Failure Modes → Canonical Pattern & Invariants → Production Checklist →
Honest Limits (`does_not_prove`)**.

Failure modes carry `DEF` IDs, patterns `PAT` IDs and checklist items `CHK`
IDs; section 3 opens with a table that links them. The format is defined in
[docs/format.md](../docs/format.md), and [docs/catalog.md](../docs/catalog.md)
indexes every entry by defect and by level.

| # | Pillar | Primary Question Answered |
|---|---|---|
| 01 | [Agent Runtime](01-agent-runtime.md) | How do I build a reliable loop, streaming transport, and provider abstraction? |
| 02 | [Context & State](02-context-and-state.md) | How do I manage context lanes, compaction, spillover, and short/long memory? |
| 03 | [Task Queue & Workers](03-task-queue-and-workers.md) | How do I control concurrency, queues, DB pools, and graceful shutdown? |
| 04 | [Multi-Agent Orchestration & HITL](04-scheduling-and-multi-agent.md) | How do I orchestrate sub-agents without hallucination cascades or approval fatigue? |
| 05 | [Durable Execution](05-durable-execution.md) | How do hour-long agent runs survive restarts, disconnects, and crashes? |
| 06 | [Retry, Timeout & Idempotency](06-retry-timeout-idempotency.md) | How do I handle `RESULT_UNKNOWN`, parameter-aware breakers, and timeout chains safely? |
| 07 | [Distributed State & Consistency](07-distributed-state-and-consistency.md) | How do multiple workers share task state without deadlocks or stale overwrites? |
| 08 | [Sandbox & Execution Env](08-sandbox-and-execution-env.md) | How do I run shell/code tools safely without tens of thousands of lines of MCP glue? |
| 09 | [Tool Infrastructure & MCP](09-tool-infrastructure-and-mcp.md) | How do I design agent-friendly tool ABIs, error hints, and capability manifests? |
| 10 | [Permissions, Security & Secrets](10-permissions-security-and-secrets.md) | How do I defend against Confused-Deputy prompt injection and secret exfiltration? |
| 11 | [Observability & Debugging](11-observability-and-debugging.md) | How do I trace runs, enforce cost ceilings, and eliminate silent degradation? |
| 12 | [Evaluation & Replay](12-evaluation-and-replay.md) | How do I prove an agent actually got better without Goodhart's Law or poisoning? |
