# Pillar 10 — Permissions, Security & Secrets (Confused-Deputy Defense)

**Updated**: 2026-11-23
**中文**: [10-permissions-security-and-secrets.zh.md](10-permissions-security-and-secrets.zh.md)

## 1. Demo vs Production Chasm

An agent architecture whose only defense against indirect prompt injection is
*"better system prompts"* or *"a second LLM guard model"* has no deterministic
boundary: both defenses are probabilistic and can be bypassed. Agents
continuously ingest attacker-controlled emails, web pages, PRs, tickets, and
logs. The threat model this pillar adopts is **Confused Deputy**: assume the
LLM can be hijacked on any turn and enforce every trust boundary
deterministically outside the model.

## 2. Real Failure Modes

- **DEF-10-01 · Read-only tool exfiltration**: Even with every write tool disabled, a
  hijacked agent that can read sensitive internal data (logs, secrets, KB) AND
  invoke an outbound read tool (`web_fetch`, external search) exfiltrates data
  by embedding it inside URL queries or search strings.
- **DEF-10-02 · Exfiltration with no outbound tool** (`evidence: public`; publicly
  reported, not from the source platform): The model emits a Markdown image or
  link whose URL carries the data and the user's client fetches it
  automatically; or it writes the data through a permitted write tool (ticket
  comment, email, commit) into a place an outsider can read.
- **DEF-10-03 · Model-supplied tenant/target IDOR**: Trusting `tenant_id`, `user_id`, or
  target URLs emitted in LLM tool arguments lets prompt injection cross tenant
  boundaries or hit cloud metadata (`169.254.169.254`).
- **DEF-10-04 · Dead security guards (data-liveness bug)**: Shipping a spend/rate guard
  that checks `execution.total_tokens` when no production path ever populates
  that column leaves the guard permanently passing `0 < limit`.
- **DEF-10-05 · Prompt framing bypasses & ReDoS**: Naive `<untrusted>` tags break under
  Unicode invisible characters (`Cf`), NFKC folding tricks, and catastrophic-
  backtracking redaction regexes.

## 3. Canonical Pattern & Invariants

Each row links a pattern to the defects it fixes and the checks that verify it.
Columns are defined in [docs/format.md](../docs/format.md).

| Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
|---|---|---|---|---|---|---|
| `PAT-10-01` | `DEF-10-03` | `CHK-10-01` `CHK-10-04` | `L1` | `single-system` | `durable` | `AISVS 9.4.1, 9.5.2, 9.5.3, 9.5.4; ASI03` |
| `PAT-10-02` | `DEF-10-01` `DEF-10-02` | `CHK-10-02` | `L2` | `single-system` | `durable` | `AISVS 2.1.2, 9.3.5; ASI01` |
| `PAT-10-03` | — | `CHK-10-01` `CHK-10-03` | `L2` | `single-system` | `durable` | `AISVS 9.2.1, 9.2.8, 9.6.3; ASI10` |
| `PAT-10-04` | `DEF-10-05` | `CHK-10-05` | `L1` | `single-system` | `durable` | — |
| `PAT-10-05` | `DEF-10-04` | `CHK-10-06` | `L2` | `single-system` | `durable` | — |

```text
Untrusted LLM Proposal
  -> Server-Side Identity & Tenant Binding (never trust model args)
  -> SecretRef Resolution Inside Workload Boundary (secret manager / KMS / HSM; zero plaintext in prompt/logs/receipts)
  -> PDP Policy Gate (Fail-Closed · Shadow -> Enforce · Canonical Args Hash Grant)
  -> PEP Execution Boundary (Egress-Isolated · Out-of-Band `safety_epoch` Emergency Stop)
```

- **PAT-10-01 · Server-bound identity, attenuating delegation & opaque `SecretRef`**:
  Distinguish accountable human, agent workload identity, runtime instance, and
  task. Use short-lived resource/audience-bound credentials where child
  authority can never exceed the parent's current scope and parent revocation
  propagates immediately. Never place raw API keys, tokens, or secret-store paths
  inside prompts, transcripts, DB plaintext, or receipts.
- **PAT-10-02 · Taint-aware read/write & egress separation**: Tag external untrusted data
  (stripping `Cf` invisibles and normalizing NFKC as prompt hygiene, never as a
  sole security boundary). Once a session reads high-sensitivity internal data,
  **disable or strictly domain-allowlist outbound network/fetch tools** to close
  read-only exfiltration. Treat two more channels as egress under the same
  taint rule: **rendered output** (strip or proxy remote images, and do not
  auto-load model-supplied URLs outside an allowlist) and **write tools whose
  destination an outsider can read**.
- **PAT-10-03 · Atomic single-use approvals & out-of-band containment**: Bind high-risk
  approvals to `(actor, task, tool, target, canonical_args_hash, expiry, nonce,
  policy_version)` and **atomically validate + consume** the approval across
  all service instances so concurrent replay executes at most once. Flipping
  the out-of-band `safety_epoch` must revoke grants, halt queued and running
  work, restrict egress, quarantine poisoned memory, and preserve evidence
  before controlled recovery.
- **PAT-10-04 · Bounded structured parsing**: Treat LLM JSON output as hostile input — cap
  JSON nesting depth, total nodes, and regex match timeouts; reject duplicate
  JSON keys and external `$ref`.
- **PAT-10-05 · Verify guard data liveness**: Every security/budget guard must have a
  verified production writer and a negative test proving an attack is rejected.

## 4. Production Checklist

- [ ] **CHK-10-01** Negative tests prove cross-tenant IDs, broadened child scopes,
      `169.254.169.254` SSRF, tampered args, and concurrent approval replays
      are rejected with an authentication, authorization, or validation
      failure.
- [ ] **CHK-10-02** High-sensitivity sessions cannot simultaneously read internal secrets/logs
      and call unrestricted outbound fetch/search tools, write to externally
      readable destinations, or have model-supplied remote URLs rendered.
- [ ] **CHK-10-03** Incident containment drills verify out-of-band stop halts queued tasks
      even when the model is unresponsive and recovery cannot reload quarantined
      memory.
- [ ] **CHK-10-04** Secret-scanning + runtime env/`/proc` checks verify zero plaintext leaks.
- [ ] **CHK-10-05** Fuzz tests feed the model-output parser deeply nested JSON,
      an oversized document, duplicate keys, an external `$ref`, and a regex
      worst case; each is rejected within a time bound.
- [ ] **CHK-10-06** For every security or budget guard, a test writes through
      the production code path and shows the guard reads a non-default value,
      and a negative test shows the guard rejects an attack.

## 5. Honest Limits (`does_not_prove`)

Deterministic boundaries contain blast radius and exfiltration channels; they
cannot eliminate semantic reasoning errors inside allowed read-only scopes.
Allowlisted destinations and covert channels (an allowed domain that logs
queries, DNS, timing) remain residual exfiltration paths.
