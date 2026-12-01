# 支柱 05 — Durable Execution（检查点、恢复与回放）

**更新日期**: 2026-11-23
**English**: [05-durable-execution.md](05-durable-execution.md)

## 1. Demo 与生产的鸿沟

推理模型的思维链是活在一次 HTTP 调用内存里的**单轮瞬时推演**。生产 Agent 工作流要跨浏览器断开、发布、限流和人工审批暂停，跑上几十分钟到数小时——这需要一台**显式、已持久化的状态机**。

## 2. 真实生产翻车现场

- **DEF-05-01 · 浏览器断开杀死后台工作**：把执行寿命绑在一条打开的 WebSocket / SSE HTTP 处理上，关标签页或网络抖动就会中止长任务。
- **DEF-05-02 · 飞行中的计划丢失**：多步计划只存在于对话散文或模型私有 thinking 块里，就无法审计，Worker 崩溃后无法续跑，也无法逐步对账。
- **DEF-05-03 · 子任务变成孤儿**：取消父运行时若不传播取消令牌，子 Agent 和沙箱进程会继续跑、继续计费。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-05-01` | `DEF-05-02` | `CHK-05-05` | `L2` | `single-system` | `durable` | — |
| `PAT-05-02` | `DEF-05-02` | `CHK-05-02` | `L2` | `derived` | `durable` | — |
| `PAT-05-03` | — | `CHK-05-02` | `L2` | `derived` | `durable` | — |
| `PAT-05-04` | — | `CHK-05-06` | `L2` | `derived` | `durable` | — |
| `PAT-05-05` | `DEF-05-02` `DEF-06-04` | `CHK-05-04` | `L2` | `derived` | `durable` | — |
| `PAT-05-06` | `DEF-05-01` | `CHK-05-01` | `L1` | `single-system` | `durable` | — |
| `PAT-05-07` | `DEF-05-02` | `CHK-05-07` | `L2` | `single-system` | `durable` | — |
| `PAT-05-08` | `DEF-05-03` | `CHK-05-03` | `L2` | `single-system` | `durable` | — |
| `PAT-05-09` | — | `CHK-05-08` | `L2` | `single-system` | `durable` | — |

### PAT-05-01 · 显式持久化的执行层级

```text
StrategicIntent -> Goal / Case -> Immutable PlanVersion -> PlanTask (DAG)
  -> TaskExecution -> Attempt -> ActionInvocation (with receipt/evidence ref)
```

### PAT-05-02 · 一等公民的耐久状态机（每层一台）

```text
TaskExecution     PLANNED -> QUEUED -> RUNNING
                  RUNNING -> CHECKPOINTED -> QUEUED      (HITL / budget / timer wait, then resume)
                  RUNNING -> QUEUED                      (attempt failed retryably or lease expired)
                  RUNNING -> COMPLETED | FAILED_SAFE | FAILED_NEEDS_OPERATOR
                  any non-terminal -> CANCELLING -> CANCELLED
                  terminal: COMPLETED, FAILED_SAFE, FAILED_NEEDS_OPERATOR, CANCELLED

Attempt           CLAIMED -> RUNNING -> SUCCEEDED | FAILED | LEASE_EXPIRED | ABORTED
                  every end state is terminal; recovery starts a new Attempt
                  with generation + 1 and never revives an old one

ActionInvocation  INTENT_RECORDED -> CONFIRMED | NOT_APPLIED | RESULT_UNKNOWN
                  RESULT_UNKNOWN -> RECONCILING -> CONFIRMED | NOT_APPLIED | ESCALATED
                  ESCALATED -> CONFIRMED | NOT_APPLIED    (human decision)
                  terminal: CONFIRMED, NOT_APPLIED
                  found in INTENT_RECORDED after a crash => RESULT_UNKNOWN
```

- **PAT-05-03 · 终态是结果，驻留态是义务**：`CHECKPOINTED`、`CANCELLING`、`RESULT_UNKNOWN`、`RECONCILING` 和 `ESCALATED` 是驻留态。每个驻留态都有负责人和期限，超过期限仍未离开的对象由清扫器升级处理。只要还有一条 `ActionInvocation` 没有定论，`TaskExecution` 就不得进入终态；确实无法定论时，它以 `FAILED_NEEDS_OPERATOR` 结束，不得以 `FAILED_SAFE` 结束。
- **PAT-05-04 · 一个可观察的副作用对应一条调用记录**：每个外部可观察的副作用单独建一条 `ActionInvocation`，这样批量操作的部分成功会按目标逐条记录，不会被藏在一个状态里。
- **PAT-05-05 · 先记日志再产生副作用，续跑以日志为准**：每一步在执行之前持久化意图，执行之后持久化结果。续跑时，已完成的步骤直接从日志读取——不重新执行，也不再让模型重新给出；未定论的有副作用步骤要先对账（支柱 06）。记录每次尝试所用的计划、Prompt、工具 schema 和策略版本；跨越发布或策略变更而暂停的运行，继续之前要重新校验授权和策略。
- **PAT-05-06 · 把 UI 连接和执行解开**：把工作持久化进耐久任务存储和 Worker 队列；客户端用序号游标（`Last-Event-ID`）附着或脱离一条 append-only 事件流，以便干净地恢复实时更新。
- **PAT-05-07 · 计划修订不可变**：重新规划生成新的带版本 `PlanVersion`，原地改写历史会毁掉精确的审计回放。
- **PAT-05-08 · 截止时间与取消要向下传播**：把父级墙钟预算分给顺序批次；把取消信号传到子运行、远程工具和沙箱进程，并核验 Worker 确实停了。两个检查点之间最长的一段，要落在退出宽限期的界以内（见[时间与预算总账](../docs/time-and-budget-ledger.zh.md)的 R4）。
- **PAT-05-09 · 先回滚，再写失败**：数据库错误中止长任务时，先显式回滚损坏的事务，再写终态失败；否则这次写入也会失败，任务会永远停在 `RUNNING`。

## 4. 上线自检清单

- [ ] **CHK-05-01** 关闭浏览器或重启 API 进程不会打断飞行中的 Agent 执行。
- [ ] **CHK-05-02** 每一次状态转移都原子持久化，并对照一张拒绝非法转移的转移表做校验；每个驻留态（`CHECKPOINTED`、`CANCELLING`、`RESULT_UNKNOWN`）都有负责人和期限。
- [ ] **CHK-05-03** 取消测试证明子 Worker 和沙箱进程会终止并释放资源。
- [ ] **CHK-05-04** 崩溃恢复测试在运行中途重启 Worker，并核验干净续跑：已完成步骤不会重复执行，未定论的副作用在模型继续之前先完成对账。
- [ ] **CHK-05-05** 对一次已结束的运行，每一个已记录的外部副作用都能从它的 `ActionInvocation` 一路向上追到尝试、执行、任务、计划版本和目标，没有孤儿记录。
- [ ] **CHK-05-06** 一个在部分目标上成功、部分目标上失败的批量动作，按每个目标一条调用记录来保存，各自带有自己的结果。
- [ ] **CHK-05-07** 运行中途重新规划会生成新的 `PlanVersion`；测试证明先前的版本没有被改动，仍然可以读取。
- [ ] **CHK-05-08** 测试在任务中途注入一次数据库错误，并证明执行以失败状态结束，而不是停留在 `RUNNING`。

## 5. 诚实边界（`does_not_prove`）

持久化状态保证的是内部控制流可以恢复。外部副作用仍然需要幂等与对账（支柱 06）。从日志续跑重现的是已记录的结果，不是模型的行为：模型、Prompt 或工具变更之后，后续走向可能与原本那次运行不同。
