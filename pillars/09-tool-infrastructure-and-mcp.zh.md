# 支柱 09 — 工具基础设施与 MCP（对 Agent 友好的 ABI）

**更新日期**: 2026-11-23
**English**: [09-tool-infrastructure-and-mcp.md](09-tool-infrastructure-and-mcp.md)

## 1. Demo 与生产的鸿沟

为一次函数调用生成合法 JSON，表面问题已经解决。生产里的真正瓶颈是 **Tool Harness**——给 AI Agent 设计一套操作系统级别的 ABI，用来约束嘈杂的真实 API、在出错时引导恢复，并强制严格的能力边界。

## 2. 真实生产翻车现场

- **DEF-09-01 · 裸 REST 倾倒撑爆预算**：把 200 多个细粒度企业 REST 端点原样暴露成 MCP 工具，会耗尽上下文 / 工具限额，并拉低工具选择准确率。
- **DEF-09-02 · 数 MB 的脏响应**：SIEM、扫描器和日志 API 返回的原始噪声会立刻淹没模型上下文，把真正的证据淹死。
- **DEF-09-03 · 机器堆栈把 Agent 困在重试里**：返回不透明的 `HTTP 422` 或原始 Python traceback，会让 Agent 原样重试同一次坏调用，直到撞上循环上限。
- **DEF-09-04 · 按名字子串判定只读会被绕过**：把名字里含 `read`、`get` 或 `check` 的工具都当成只读，既脆弱也可被绕过。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-09-01` | `DEF-09-01` | `CHK-09-05` | `L1` | `single-system` | `durable` | — |
| `PAT-09-02` | `DEF-09-02` | `CHK-09-02` | `L1` | `single-system` | `durable` | `AISVS 10.4.1, 10.4.5` |
| `PAT-09-03` | `DEF-09-03` | `CHK-09-03` | `L1` | `single-system` | `durable` | — |
| `PAT-09-04` | `DEF-09-04` | `CHK-09-01` `CHK-09-04` | `L2` | `derived` | `durable` | `AISVS 9.2.3, 9.3.3, 9.3.4, 10.4.8; ASI02, ASI04` |
| `PAT-09-05` | — | `CHK-09-04` | `L2` | `single-system` | `durable` | `ASI03` |
| `PAT-09-06` | `DEF-09-01` | `CHK-09-06` | `L1` | `single-system` | `model-dependent` | — |

### PAT-09-01 · 分层工具 ABI（固定原语 + 受控沙箱 + 结晶）

| 负载形态 | 最合适的机制 | 原因 |
|---|---|---|
| 高频、受治理的读（遥测、查找表） | **固定语义原语**（例如 6–10 个下钻工具：source → entity → signal → count → raw sample） | 服务端注入租户范围、确定性预算、分页，避免 SQL / API 幻觉 |
| 改变外部状态的写与合规 SOP | **固定的变更类工具 + 确定性 playbook** | 严格 schema 校验、幂等键、HITL 批准、审计回执 |
| 长尾的即席数据分析与复杂核验 | **加固沙箱脚本**（支柱 08） | 好过堆出数百个易碎的一次性 API 包装 |
| 跨多个任务反复出现的沙箱脚本 | **结晶成带版本的工具 / skill** | 把低延迟、测试和确定性治理固定下来 |

- **PAT-09-02 · 每次工具调用都走洋葱中间件**：`Capability & Grant Check -> Scope Injection -> Rate/Budget Cap -> Execution -> Redaction & Framing -> Field Projection & Pagination -> Spillover & Byte-Slicing -> Actionable Error Hints`。
- **PAT-09-03 · 让错误对 Agent 可操作**：把失败翻译成具体的下一步（例如 `422 budget exceeded` 时：*「不要原样重试；收窄时间窗、缩短数据集列表，或加上实体过滤」*）。
- **PAT-09-04 · 默认取最严值的签名清单**：在摘要钉死的能力清单里，为每个工具声明四个互相独立的属性：`effect`（`none` / `reversible` / `externally_reversible` / `irreversible`）、`reads_sensitivity`（工具可能返回的最高数据级别）、`egress`（`none` / `allowlisted` / `open`），以及 `returns_untrusted`（结果里是否可能带有攻击者控制的内容）。没有声明的属性一律取最严格的值。只有一个 `read_only` 标志是不够的：`effect: none` 且 `egress: open` 的工具仍然是一条外泄通道（支柱 10）。MCP 工具目录被抽换或 schema 漂移时失败关闭。
- **PAT-09-05 · 按协议区分的 MCP / A2A 授权**：对 HTTP MCP 应用 OAuth audience / resource 绑定，并严格禁止上游 token 透传（禁止假定 HTTP OAuth 模型可以原样套到本地 stdio 工具上，后者依赖操作系统和沙箱边界）。已认证的 agent card 只标识对端——它本身不授予执行权限。
- **PAT-09-06 · 工具表面硬上限**：限制暴露工具的数量和 schema 总字节数，专用工具组按需加载。模型供应商的硬上限（例如 128 个工具）只是天花板；实际上限要根据自己测得的「工具数对选择准确率」曲线来定。

## 4. 上线自检清单

- [ ] **CHK-09-01** 工具风险属性（`effect`、`reads_sensitivity`、`egress`、`returns_untrusted`）来自显式签名清单，禁止按工具名字子串匹配；没有声明的属性默认取最严格的值。
- [ ] **CHK-09-02** 每个工具都强制分页、大小上限、脱敏和溢出引用，且不丢证据 ID。
- [ ] **CHK-09-03** 常见的 `4xx` / `429` / `timeout` 错误返回可操作的恢复提示。
- [ ] **CHK-09-04** 连接时核验 MCP 服务器工具摘要（漂移则失败关闭），HTTP MCP 测试拒绝错误 audience 的 token 和 token 透传。
- [ ] **CHK-09-05** 工具目录记录每个已暴露工具所属的层级；出现没有层级的工具，或被直接暴露的上游原始端点时，测试失败。
- [ ] **CHK-09-06** 暴露的工具数量或 schema 总字节数超过配置的上限时，启动检查失败；并有评测记录该上限下的工具选择准确率。

## 5. 诚实边界（`does_not_prove`）

干净的工具 ABI 改善的是可靠性与收口。阻止由恶意 Prompt 驱动的调用，仍然需要支柱 10。
