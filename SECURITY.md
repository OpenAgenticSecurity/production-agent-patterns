# Security Policy

## Scope

`production-agent-patterns` contains guidance, a docs checker, a catalog
generator, and probes that adopters run against their own configuration.
Adopters act on this material, so a flaw here can weaken a control somewhere
else.

In scope:

- Guidance that is unsafe by default: a pattern, check, or binding that, when
  followed as written, removes a trust boundary or leaks a secret.
- A probe that answers `PASS` for a configuration that violates the rule it
  claims to check, or that reports `UNKNOWN` as `PASS`.
- A way to make `make check` pass on content that breaks a rule in
  [docs/format.md](docs/format.md).
- A shipped workflow that leaks credentials or runs unpinned third-party code.
- Internal identifiers, host paths, credentials, or customer data committed to
  this repository.

Out of scope: weaknesses in an adopter's own system, and the limits each pillar
states under *Honest Limits*.

## Supported Versions

Fixes are made on `main`. There is no tagged release yet.

## Reporting a Vulnerability

1. **Do not** open a public issue with exploit details before triage.
2. Report privately through
   [GitHub Security Advisories](https://github.com/OpenAgenticSecurity/production-agent-patterns/security/advisories/new).
3. Include the affected file or entry ID, a minimal reproduction, the behavior
   you expected, and the behavior you observed.

Every fix to `scripts/` or `probes/` ships with a regression test that fails on
the vulnerable revision.

## Security Design Expectations

- Checkers and probes **fail closed** on missing values, malformed input, and
  unreadable files.
- `NOT_RUN`, `UNKNOWN`, and `RESULT_UNKNOWN` are never replaced with `PASS`.
- No raw credentials, tokens, private keys, or host-specific user paths in
  fixtures, logs, examples, or documentation.
