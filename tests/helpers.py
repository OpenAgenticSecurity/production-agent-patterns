"""Shared test fixture: a minimal repository that satisfies every rule.

Tests copy this tree into a temporary directory and break exactly one thing.
"""
from __future__ import annotations

import pathlib
import sys
import textwrap

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO))

EN_SECTIONS = (
    "## 1. Demo vs Production Chasm",
    "## 2. Real Failure Modes",
    "## 3. Canonical Pattern & Invariants",
    "## 4. Production Checklist",
    "## 5. Honest Limits (`does_not_prove`)",
)

PILLAR_EN = textwrap.dedent(
    """\
    # Pillar 01 — Alpha

    **Updated**: 2026-11-23
    **中文**: [01-alpha.zh.md](01-alpha.zh.md)

    ## 1. Demo vs Production Chasm

    A demo works; production does not.

    ## 2. Real Failure Modes

    - **DEF-01-01 · First defect**: It breaks after 3 retries.
    - **DEF-01-02 · Second defect** (`evidence: public`; reported elsewhere): It
      leaks.

    ## 3. Canonical Pattern & Invariants

    Each row links a pattern to its defects and checks.

    | Pattern | Fixes | Checked by | Level | Evidence | Durability | External |
    |---|---|---|---|---|---|---|
    | `PAT-01-01` | `DEF-01-01` | `CHK-01-01` | `L1` | `single-system` | `durable` | `AISVS 9.1.1, 9.1.2; ASI08` |
    | `PAT-01-02` | `DEF-01-02` | `CHK-01-01` `CHK-01-02` | `L2` | `derived` | `model-dependent` | — |

    ### PAT-01-01 · Heading pattern

    ```text
    budget > timeout
    ```

    - **PAT-01-02 · Bullet pattern**: Keep the secret out of reach.

    ## 4. Production Checklist

    - [ ] **CHK-01-01** A contract test asserts the budget. Probe:
          [`probes/demo.py`](../probes/demo.py).
    - [ ] **CHK-01-02** A negative test shows the leak is closed.

    ## 5. Honest Limits (`does_not_prove`)

    This proves nothing about other systems.
    """
)

PILLAR_ZH = textwrap.dedent(
    """\
    # 支柱 01 — Alpha

    **更新日期**: 2026-11-23
    **English**: [01-alpha.md](01-alpha.md)

    ## 1. Demo 与生产的鸿沟

    Demo 能跑，生产不行。

    ## 2. 真实生产翻车现场

    - **DEF-01-01 · 第一个缺陷**：重试 3 次之后坏掉。
    - **DEF-01-02 · 第二个缺陷**（`evidence: public`；别处报道）：会泄漏。

    ## 3. 规范架构模式与不变量

    每一行把一个模式连到它的缺陷和检查项。

    | 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
    |---|---|---|---|---|---|---|
    | `PAT-01-01` | `DEF-01-01` | `CHK-01-01` | `L1` | `single-system` | `durable` | `AISVS 9.1.1, 9.1.2; ASI08` |
    | `PAT-01-02` | `DEF-01-02` | `CHK-01-01` `CHK-01-02` | `L2` | `derived` | `model-dependent` | — |

    ### PAT-01-01 · 标题型模式

    ```text
    budget > timeout
    ```

    - **PAT-01-02 · 条目型模式**：让密钥处在够不到的地方。

    ## 4. 上线自检清单

    - [ ] **CHK-01-01** 有契约测试断言预算。探针：[`probes/demo.py`](../probes/demo.py)。
    - [ ] **CHK-01-02** 有负向测试证明泄漏已封住。

    ## 5. 诚实边界（`does_not_prove`）

    这证明不了其他系统的情况。
    """
)

BINDING = textwrap.dedent(
    """\
    # Binding: Demo Stack

    **Slot**: queue and worker runtime
    **Evidence**: single-system
    **Identifiers**: `DemoTimeout`, `demo_pool_size`

    | Entry | Role in the kernel | Setting or API in this stack | Default trap | How to check |
    |---|---|---|---|---|
    | `PAT-01-01` | `budget` | `demo_pool_size` | Defaults to 5 | Read the deployed config |
    | `PAT-01-02` | soft-timeout signal | `DemoTimeout` | Swallowed by generic handlers | Grep the handlers |
    """
)

FILES = {
    "README.md": "# Demo\n\n**English** | [中文](README.zh.md)\n\nSee [Alpha](pillars/01-alpha.md) and the [catalog](docs/catalog.md).\n",
    "README.zh.md": "# Demo\n\n[English](README.md) | **中文**\n\n见 [Alpha](pillars/01-alpha.zh.md) 和[目录](docs/catalog.zh.md)。\n",
    "pillars/README.md": "# Pillars\n\n- [Alpha](01-alpha.md)\n",
    "pillars/README.zh.md": "# 支柱\n\n- [Alpha](01-alpha.zh.md)\n",
    "pillars/01-alpha.md": PILLAR_EN,
    "pillars/01-alpha.zh.md": PILLAR_ZH,
    "docs/format.md": "# Format\n\nEntries have IDs.\n",
    "docs/format.zh.md": "# 格式\n\n条目有编号。\n",
    "bindings/README.md": "# Bindings\n\nOne file per stack.\n",
    "bindings/demo.md": BINDING,
    "probes/demo.py": "print('PASS')\n",
}


def make_repo(target: pathlib.Path, generate: bool = True) -> pathlib.Path:
    """Write the fixture into `target` and, by default, its generated files."""
    for rel, content in FILES.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    if generate:
        import build_catalog

        outputs, errors = build_catalog.outputs(target)
        assert not errors, errors
        for rel, content in outputs.items():
            path = target / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    return target


def edit(root: pathlib.Path, rel: str, old: str, new: str, count: int = 1) -> None:
    """Replace `old` with `new` in one fixture file; the match must be exact."""
    path = root / rel
    text = path.read_text(encoding="utf-8")
    assert text.count(old) >= 1, f"{rel}: {old!r} not found"
    path.write_text(text.replace(old, new, count), encoding="utf-8")
