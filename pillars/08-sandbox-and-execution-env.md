# Pillar 08 — Sandbox & Execution Environment

**Updated**: 2026-11-23
**中文**: [08-sandbox-and-execution-env.zh.md](08-sandbox-and-execution-env.zh.md)

## 1. Demo vs Production Chasm

Running agent-generated shell commands or scripts directly on the host or inside
an over-privileged container turns any prompt injection or coding bug into full
host compromise. Conversely, wrapping every specialized execution engine in its
own bespoke remote MCP service spawns tens of thousands of lines of brittle
cross-repo glue.

## 2. Real Failure Modes

- **DEF-08-01 · Glue-code explosion from per-engine MCP wrappers**: Maintaining signed
  caller context, cancellation propagation, failure projection, and HITL across
  separate remote execution MCP servers consumed tens of thousands of lines of
  glue and slowed core delivery.
- **DEF-08-02 · Per-command SSH stalls**: Opening a fresh SSH connection per agent command
  worked in unit tests and stalled multi-hour workflows with 100+ commands.
- **DEF-08-03 · Broken non-root illusion**: Setting `USER nonroot` provided zero real
  isolation when mounted service-account token files had mode `0644` and
  `/proc/1/environ` was readable by the same UID.
- **DEF-08-04 · Sandbox as lateral-movement pivot**: Leaving default unrestricted outbound
  egress enabled lets a hijacked sandbox scan internal VPC/cluster metadata
  (`169.254.169.254`) or exfiltrate workspace files.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-08-01` | `DEF-08-01` | `CHK-08-01` `CHK-08-04` | `L1` | `single-system` | `durable` | — |
| `PAT-08-02` | `DEF-08-03` `DEF-08-04` | `CHK-08-02` `CHK-08-03` `CHK-08-04` | `L1` | `single-system` | `durable` | `AISVS 9.3.1; ASI05` |
| `PAT-08-03` | — | `CHK-08-06` | `L2` | `derived` | `durable` | `AISVS 9.3.1; ASI05` |
| `PAT-08-04` | `DEF-08-02` | `CHK-08-07` | `L2` | `single-system` | `durable` | — |
| `PAT-08-05` | `DEF-03-04` | `CHK-08-08` | `L1` | `single-system` | `durable` | — |
| `PAT-08-06` | — | `CHK-08-09` | `L2` | `single-system` | `durable` | — |
| `PAT-08-07` | — | `CHK-08-05` | `L2` | `single-system` | `durable` | — |

- **PAT-08-01 · Unified profile-based sandboxes over heavy bespoke MCP engines**: Provide
  one hardened sandbox substrate with declarative per-scenario profiles (pinned
  immutable image digest, CPU/memory/PID/wall-clock caps, pre-installed toolset)
  bound per session. This default fits engines you own that are essentially
  tools plus scripts; a separately owned, stateful, or licensed engine still
  warrants a remote service boundary.
- **PAT-08-02 · Hardened container baseline**:
  ```text
  read-only root filesystem · all capabilities dropped · no privilege escalation
  memory, CPU, and process-count caps · scratch space non-executable and size-capped
  no network by default (explicit egress allowlist only when strictly required)
  ```
  Keep credentials out of reach of the UID that runs agent commands: mount no
  secret or service-account token unless strictly required, and give a
  required one to a different UID with mode `0600`. A `0600` file owned by the
  agent's own UID is still readable by every command the agent runs. Block
  host env leakage via `/proc`.
- **PAT-08-03 · Isolation tier follows what runs, not convenience**: Pillar 10 assumes the
  model can be hijacked on any turn, so model-generated commands never qualify
  for the first tier below.
  - Operator-authored, reviewed scripts for one tenant: the hardened container
    baseline above.
  - Model-generated commands, or any session that has ingested untrusted
    content: the baseline plus no ambient credentials, default-deny egress, and
    a per-session workspace; prefer a user-space kernel or microVM.
  - Multi-tenant execution, or code that is hostile by assumption (exploit
    verification, untrusted repositories): microVM or user-space-kernel
    isolation with a kernel per tenant and strict egress.
- **PAT-08-04 · Long-path transport resilience**: For persistent remote terminals, reuse
  one multiplexed connection instead of opening one per command, send
  echo-based heartbeats, back off exponentially with a bound, and decode
  output tolerantly so that one invalid byte never aborts a session.
- **PAT-08-05 · Build-time dependencies only**: Install all runtime tools and libraries at
  image build time; forbid `curl | sh` or dynamic network installs at startup.
- **PAT-08-06 · Session binding & workspace reconciliation**: Enforce canonical path
  containment (rejecting `..` and escaping symlinks), serialize concurrent
  sandbox writes per session, and reconcile partial files cleanly on timeout.
- **PAT-08-07 · Shared-cache trust partitioning**: Never mount a writable shared dependency
  store (package directories, virtual environments, build caches) across
  mutually untrusted tasks
  or between candidate execution and a protected verifier. Mount shared stores
  read-only or partition copies per trust boundary, and isolate evaluation
  trials so a prior trial cannot contaminate the next.

## 4. Production Checklist

- [ ] **CHK-08-01** Sandbox images are pinned by immutable `@sha256:...` digest (never `:latest`).
- [ ] **CHK-08-02** Default sandbox runs with no network (or a strict egress firewall
      blocking RFC1918, loopback, and `169.254.169.254`).
- [ ] **CHK-08-03** Negative container test verifies the UID that runs agent commands cannot
      read host secrets, mounted SA tokens, or `/proc/1/environ`.
- [ ] **CHK-08-04** Hard CPU, memory, PID, disk, and wall-clock caps are enforced outside the
      guest process.
- [ ] **CHK-08-05** Shared caches are mounted read-only or trust-partitioned, and consecutive
      eval trials prove zero cross-trial filesystem or cache contamination.
- [ ] **CHK-08-06** Every sandbox profile declares its isolation tier, and a
      test shows a session that runs model-generated commands cannot start on
      the first tier.
- [ ] **CHK-08-07** A run of at least 100 sequential commands reuses one
      connection, recovers from a dropped connection with bounded backoff, and
      decodes invalid bytes without aborting.
- [ ] **CHK-08-08** Sandboxes and workers start with outbound network disabled;
      a start-up step that tries to install anything fails the test.
- [ ] **CHK-08-09** Negative tests show that `..` segments and symlinks leaving
      the workspace are rejected, and that concurrent writes in one session are
      serialized.

## 5. Honest Limits (`does_not_prove`)

Process-level or container isolation without network restriction cannot stop
exfiltration, and a shared-kernel container is not a boundary against a kernel
exploit whatever its flags. The tiers above reduce exposure; they do not prove
the absence of an escape path.
