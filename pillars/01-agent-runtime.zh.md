# 支柱 01 — Agent Runtime（执行循环、工具调用、流式传输与会话）

**更新日期**: 2026-11-23
**English**: [01-agent-runtime.md](01-agent-runtime.md)

## 1. Demo 与生产的鸿沟

Notebook 里 40 行 `while True` 调 LLM API 就能跑通。到了生产环境，供应商协议会随版本漂移（`thinking`、`redacted_thinking`、`thinking_signatures`），流式端点会被 HTTP 压缩卡住，未关闭的异步 SDK 客户端还会在数小时后把 Worker 打崩。

## 2. 真实生产翻车现场

- **DEF-01-01 · 静默 `EMPTY_RESPONSE` 卡死**：推理模型把整轮输出预算耗在私有 `thinking` 块里，既不产出可见文本，也不发起工具调用，运行被提前终止。
- **DEF-01-02 · GZip 中间件堵死 SSE**：全局 HTTP 压缩会把 `text/event-stream` 块缓冲到刷新阈值，实时 UI 流被冻住。
- **DEF-01-03 · 模型升级带来的协议漂移**：未归一化的供应商响应（新的 `finish_reason`、大小写漂移的工具标记如 `ASK_HUMAN` 与 `ask_human`、或对不上的 SDK 鉴权头）会打断多轮会话。
- **DEF-01-04 · 异步客户端泄漏**：每一轮都新建 `httpx.AsyncClient` / LLM SDK 客户端且没有显式销毁，持续负载下会抛出 `RuntimeError: Event loop is closed`。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-01-01` | — | `CHK-01-03` | `L1` | `single-system` | `durable` | — |
| `PAT-01-02` | `DEF-01-03` | `CHK-01-02` | `L1` | `single-system` | `durable` | — |
| `PAT-01-03` | `DEF-01-01` | `CHK-01-02` | `L1` | `single-system` | `model-dependent` | — |
| `PAT-01-04` | `DEF-01-02` | `CHK-01-01` | `L1` | `single-system` | `durable` | — |
| `PAT-01-05` | `DEF-01-04` | `CHK-01-04` | `L1` | `single-system` | `durable` | — |

```text
Session Input -> Canonical Turn State -> Provider Adapter (normalized IR)
  -> Structured Tool/Action Proposal -> Policy & Argument Validator
  -> Deterministic Executor -> Normalized Observation -> Event Stream (SSE)
```

- **PAT-01-01 · 推理与执行分离**：模型调用只提供建议；每一次工具调用都经过确定性 schema 校验，并穿过独立的执行边界。
- **PAT-01-02 · 在一层薄适配器里收口供应商差异**：把供应商的推理块、停止原因、鉴权头和工具调用信封翻译成统一的内部回合表示；对大小写敏感的控制标记，对照封闭的工具注册表做确定性归一。
- **PAT-01-03 · 显式处理 `EMPTY_RESPONSE`**：识别零可见输出且零工具调用的回合；在标记失败之前，带明确指引做有界恢复重试。
- **PAT-01-04 · 按响应类型流式输出**：当 `Content-Type` 为 `text/event-stream` 时绕过缓冲型压缩中间件；发出分型的生命周期事件（`thought -> action -> observation -> final_answer | paused | failed`）。
- **PAT-01-05 · 客户端生命周期有明确所有者**：每个 LLM、HTTP、DB 和缓存客户端都有唯一的所有者，由它的作用域负责关闭：要么是一段词法作用域，要么是应用的生命周期。

## 4. 上线自检清单

- [ ] **CHK-01-01** 流式 SSE 端点显式绕过 GZip / 缓冲中间件。
- [ ] **CHK-01-02** 供应商升级要通过固定的多轮协议测试（含推理块、`EMPTY_RESPONSE` 与并行工具调用）。
- [ ] **CHK-01-03** 工具参数按封闭 schema 校验（JSON 深度有界、节点数有界、无外部 `$ref`、正则为线性时间）。
- [ ] **CHK-01-04** 运行时发出任何客户端泄漏告警，测试都会失败。

## 5. 诚实边界（`does_not_prove`）

干净的运行时循环只保证传输与生命周期卫生。错误的工具选择、提示注入和费用失控，分别要靠支柱 02、06、10 和 11。
