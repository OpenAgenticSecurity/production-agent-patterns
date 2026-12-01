# 支柱 06 — Retry、Timeout、幂等与爆炸半径控制

**更新日期**: 2026-11-23
**English**: [06-retry-timeout-idempotency.md](06-retry-timeout-idempotency.md)

## 1. Demo 与生产的鸿沟

面对第三方 API（Git、邮件、云、IAM、EDR、工单），网络超时会把操作留在 **`RESULT_UNKNOWN`**（「请求已发出，确认未收到」）。跨供应商 API 不存在分布式 exactly-once；盲目重试会把真实世界的副作用做两遍。

## 2. 真实生产翻车现场

- **DEF-06-01 · 幼稚的循环熔断误杀合法运行**：按裸 `tool_id` 统计连续调用，会把合法地连续读三个不同文件的 Agent 直接中止。
- **DEF-06-02 · 超时链倒置**：`task_soft_limit > task_hard_limit` 或 `task_hard_limit > redelivery_deadline`（即 broker 的可见性超时）会让 broker 把仍在运行的任务重新投递给第二个 Worker，副作用执行两次。
- **DEF-06-03 · 软超时被吞掉**：在宽泛的 `except Exception` 里抓住 `SoftTimeLimitExceeded`，会挡住优雅清理，直到 SIGKILL 留下脏状态。
- **DEF-06-04 · 对 `RESULT_UNKNOWN` 盲目重试**：重试超时的 `git push`、支付、防火墙阻断或建单，会造成重复变更。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-06-01` | `DEF-06-02` | `CHK-06-01` | `L2` | `derived` | `durable` | `AISVS 9.1.1` |
| `PAT-06-02` | — | `CHK-06-05` | `L1` | `single-system` | `durable` | — |
| `PAT-06-03` | `DEF-06-04` | `CHK-06-04` | `L2` | `derived` | `durable` | — |
| `PAT-06-04` | `DEF-06-04` | `CHK-06-02` `CHK-06-04` | `L2` | `single-system` | `durable` | — |
| `PAT-06-05` | `DEF-06-01` | `CHK-06-03` | `L1` | `single-system` | `durable` | `AISVS 9.1.2` |
| `PAT-06-06` | — | `CHK-06-06` | `L2` | `single-system` | `durable` | `AISVS 9.1.1, 9.2.3, 9.2.4, 9.6.3; ASI08` |
| `PAT-06-07` | `DEF-06-03` | `CHK-06-07` | `L2` | `single-system` | `durable` | — |

### PAT-06-01 · 把时间与预算总账写成契约测试

```text
redelivery_deadline > stale_cleanup_threshold > task_hard_limit > task_soft_limit
task_soft_limit > sub_agent_budget
sub_agent_budget >= sum( call_timeout * (max_retries + 1) + total_backoff ) + overhead
```

一次 LLM 调用和一次工具调用是兄弟关系：它们各自受包含它的作用域约束，谁都不必比谁长。作用域预算必须盖住它里面所有调用的总和（重试也算在内），否则就要按绝对截止时间来执行。完整规则（包括退出宽限期的界）见[时间与预算总账](../docs/time-and-budget-ledger.zh.md)。

- **PAT-06-02 · 客户端不许无界**：每个 LLM SDK、HTTP 客户端和缓存套接字都要设置显式的 connect、read、write 和 pool 超时。
- **PAT-06-03 · 先分类再重试，重试只有一个主人**：只重试已知可以安全重复的失败（幂等读、明确可重试的状态码），使用有上限的指数退避加抖动，并遵守服务端给出的重试提示。客户端库、应用层和队列的重试是相乘的；每一类失败只让一层持有重试预算。
- **PAT-06-04 · 变更类操作遇到 `RESULT_UNKNOWN` 时禁止盲目重试**：
  1. 发送**之前**先把意图持久化：一条 `ActionInvocation`，带上由 `(task_id, step_id, canonical_args_hash)` 派生的确定性**幂等键**。
  2. 写操作超时时标记 `RESULT_UNKNOWN`，并先对外部系统做一次独立的 **read-after-write 对账查询**，再决定重放、对账或升级到 HITL。
  3. 续跑时，先对账每一条已记录但未确认的调用，再让模型给出下一步动作。幂等键只能给同一个提议的重试去重；模型换了参数重新提议同一个动作，得到的是一把新键。
- **PAT-06-05 · 感知参数的分级循环熔断**：按 `(tool_name, canonical_args_hash)` 跟踪重复（禁止只看裸 `tool_name`）。触及软上限时注入结构化恢复指引；触及硬上限时强制综合已收集的事实，禁止静默死亡。
- **PAT-06-06 · 三层爆炸半径治理**：
  1. **执行前的物理上限**，独立于 LLM（每小时最大主机数 / 动作数；受保护关键资产拒绝名单）。
  2. **可逆优先并带 TTL**（优先有时限的动作，并在执行之前登记补偿 / 回滚句柄）。
  3. **带外急停**（`safety_epoch` 在 LLM 循环之外原子地使活动授权失效）。
- **PAT-06-07 · 软超时信号必须能走到清理逻辑**：赶在任何通用异常处理之前抓住运行时的软超时信号，刷出状态，然后重新抛出。

## 4. 上线自检清单

- [ ] **CHK-06-01** 自动化契约测试对已部署的配置执行时间与预算总账的规则，包含重试乘数；测试读不到的值会使测试失败。探针：[`probes/time_budget_ledger.py`](../probes/time_budget_ledger.py)。
- [ ] **CHK-06-02** 每个变更类工具都在发送之前记录意图，并定义幂等键和只读状态探针（供应商支持时还要有补偿动作）。
- [ ] **CHK-06-03** 循环检测器对 `(tool_name, canonical_args)` 做哈希，并能干净终止。
- [ ] **CHK-06-04** 非幂等的前后端 POST 在没有幂等键时禁止自动重试。
- [ ] **CHK-06-05** 启动时，每个 LLM、HTTP 和缓存客户端都报告显式的 connect、read、write 和 pool 超时；有任何一个超时未设置，检查即失败。
- [ ] **CHK-06-06** 一次植入的运行试图超出每小时动作上限、触碰受保护资产，并在急停触发之后继续动作；它在每一层都被拦下，且不需要模型配合。
- [ ] **CHK-06-07** 测试在一个带有通用异常处理的任务里触发软超时信号，并证明清理逻辑被执行，信号继续向外传播。

## 5. 诚实边界（`does_not_prove`）

许多第三方 API 没有原生幂等键或原子回滚。供应商无法支持对账时，就降低自治程度并要求人工批准。
