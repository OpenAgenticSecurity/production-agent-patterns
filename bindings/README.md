# Stack Bindings

The pillars state every invariant in role terms: a *redelivery deadline*, a
*soft-timeout signal*, a *maximum number of connections per process*. A binding
says what that role is called on one concrete stack, which default violates the
invariant, and how to check it.

Bindings are English-only and data-like. The kernel text in `pillars/` and
`docs/` is mirrored in Chinese; bindings are not.

## File Format

One file per stack, `bindings/<stack>.md`:

- `# Binding: <Name>` as the title.
- `**Slot**:` the role the stack plays (see the list below).
- `**Evidence**:` where the mapping comes from. `single-system` means it was in
  use on the source platform; versions there were not recorded.
- `**Verified**:` which defaults were read from the installed library, with
  versions and date. Anything not listed there is documented behavior that was
  not re-verified.
- `**Identifiers**:` every stack-specific name used in the file, as code spans.
  `make check` rejects these names in sections 3 and 4 of any pillar, which is
  what keeps the kernel neutral.
- One table. Each row maps one catalog entry (`PAT-…`, `CHK-…` or `DEF-…`) to a
  setting or API, its default trap, and a way to check it.

## Slots

Model SDK or gateway · agent framework · queue and worker runtime · durable
execution engine · transactional database · database access layer · cache and
coordination · deployment platform · sandbox runtime · remote terminal
transport · tool protocol SDK · policy engine · observability · service runtime
and HTTP client.

## Rules

- **No binding without evidence.** A row needs either a check that can be run
  or an observation from a production system. Do not add a library because it
  is popular.
- **A binding is also a known use.** A binding backed by production evidence
  counts as one independent report toward the `replicated` evidence grade (see
  [docs/format.md](../docs/format.md)).
- **Bindings expire.** Library defaults change. A `**Verified**` line older
  than twelve months is stale and must be re-verified or removed.
- **Roles that do not exist are stated.** If a stack has no equivalent of a
  role, write "none" and why; do not leave the row out.

## Honest Limits (`does_not_prove`)

A binding maps names. It does not show that a deployment sets these values;
only running the check does. `make check` validates the entries a binding
references and its identifier list; it does not check the age of a
`**Verified**` line.
