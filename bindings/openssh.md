# Binding: OpenSSH

**Slot**: remote terminal transport
**Evidence**: single-system
**Verified**: nothing re-verified here; every default below is documented behavior
**Identifiers**: `OpenSSH`, `ControlMaster`, `ControlPersist`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-08-04` | one multiplexed connection for the session | `ControlMaster auto` with `ControlPersist` | Multiplexing is off by default, so each command pays a full handshake and long runs stall (`DEF-08-02`) | Count connections during a run of 100 commands |
