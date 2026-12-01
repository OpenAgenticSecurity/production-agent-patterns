# Binding: Docker

**Slot**: sandbox runtime
**Evidence**: single-system
**Verified**: nothing re-verified here; every default below is documented behavior
**Identifiers**: `Docker`, `--read-only`, `--cap-drop`, `--security-opt`, `--memory`, `--cpus`, `--pids-limit`, `--tmpfs`, `--network=none`

| Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
|---|---|---|---|---|
| `PAT-08-02` | read-only root, dropped capabilities, no privilege escalation | `--read-only --cap-drop=ALL --security-opt=no-new-privileges` | The root filesystem is writable and a default capability set is granted | `docker inspect` on the running sandbox |
| `PAT-08-02` | memory, CPU and process-count caps | `--memory=512m --cpus=1 --pids-limit=64` (the values used on the source platform) | No limit unless one is set | `docker inspect`, and `CHK-08-04` |
| `PAT-08-02` | non-executable, size-capped scratch space | `--tmpfs=/tmp:rw,noexec,nosuid,size=64m` | None | Try to execute a file written to scratch |
| `PAT-08-02` | no network by default | `--network=none` | The default bridge network allows outbound connections (`DEF-08-04`) | Negative test: an outbound connection fails (`CHK-08-02`) |
