# Adoption, Conformance and Assurance Boundaries

**Status:** adoption guidance, not a verified runtime certification. **中文：** [adoption-and-assurance.zh.md](adoption-and-assurance.zh.md).

## 1. A three-step path for runtime teams

1. **Select one real failure boundary.** Start with [the ticket write example](quickstart.md), or find a defect in [the catalog](catalog.md). State which user, tenant, tool and external side effect are in scope.
2. **Apply the hardening.** Trace one `DEF` to a `PAT`, then map generic terms to your actual stack through [bindings](../bindings/README.md). Document the required dependencies and counterexamples.
3. **Verify in your system.** Run the linked `CHK` procedure against a test environment, record actual side effects, negative tests, post-failure reconciliation and evidence limitations. A repository example or static configuration probe is not a runtime conformance test.

For example, for the lost-reply-after-commit failure (`DEF-06-04`), test the same operation with a stable idempotency key; drop a successful response; verify the first outcome is `RESULT_UNKNOWN`; independently query the external system; reject changed payloads with the same key. A local in-memory example shows vocabulary, not real remote-system behavior.

## 2. What makes a Conformance check useful

Each adopter-side check should record:

| Field | Expected evidence |
|---|---|
| Target | Product, version, commit, runtime config and environment |
| Risk | DEF/PAT/CHK IDs, tenant/actor, side-effect type and authorization |
| Preconditions | Tool capabilities and assumptions (e.g., server-supported idempotency or fencing) |
| Stimulus | Exact request, injected failure and retry sequence |
| Oracle | Independent readback or a verifiable state transition |
| Result | `PASS`, `FAIL`, `UNKNOWN` or `NOT_RUN` |
| Limitations | Properties not exercised and `does_not_prove` |

An ID reference does not make the test executable; a passing static probe establishes only its declared-input predicate. A single test cannot prove the general absence of duplicate writes, unauthorized effects or data exfiltration.

## 3. Verification classes and their boundaries

| Class | Good for | Does not prove |
|---|---|---|
| Static / declared-configuration probes | Timeout, pool and threshold inequalities | That production applies these values |
| Integration / state-readback | End-to-end tool effect and authorization | All concurrency and outage cases |
| Fault injection / concurrency | Timeout-after-commit, stale writer, worker restart | Unexplored interleavings |
| Adversarial / policy | Cross-tenant read, prompt-injection-to-tool and delegation misuse | Safety for all attacks and models |
| Independent production observation | Drift, cost caps, incident recovery | Correctness beyond observed periods |

Use existing tools where they fit; do not add a monolithic runtime dependency to use this catalog.

## 4. Relationship to delivery and experience

- [agentic-sdlc](https://github.com/OpenAgenticSecurity/agentic-sdlc) governs how an Agent-generated code change is tested, reviewed and merged. It does not make the running agent's tools safe.
- A separate product-experience/design process may verify visual and interaction quality of an agent UI. It is distinct from runtime side-effect, privacy, and policy assurances.
- `RUNTIME-L1/L2/L3` adoption levels here are **not** the same axis as the `SDLC-L0/L1/L2` delivery tiers. Report them separately.

## 5. What is required for usable Agentic System Assurance

A future assurance implementation needs machine-readable **Intent**, **Identity/Grant**, **Execution/Effect**, **Evidence** and **Decision** contracts. The control plane determines permission; an execution boundary enforces it; independent evidence validates actual effects. The judge cannot rely only on the agent's account of what happened.

The current catalog is a traceability knowledge base. The three existing probes validate declared inputs. This repository does not currently provide a trusted remote observer, production-wide conformance suite, runtime authorization gateway or independently replicated evidence for its patterns. Do not claim those capabilities until a real adopter demonstrates them.

## 6. Adoption success criteria

A new team should be able to reproduce one failure, select a relevant pattern, exercise the associated `CHK` against its own adapter, produce reviewable evidence, and explain the remaining unknowns. Track time to first meaningful failure reproduced, verification coverage by risk and false-green incidents rather than catalog size alone.
