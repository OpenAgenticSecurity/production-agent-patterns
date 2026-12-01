# 术语表

**状态**: 每个术语只有一个定义；各支柱直接使用这些术语，不再重新定义
**更新日期**: 2026-12-01
**English**: [glossary.md](glossary.md)

| 术语 | 定义 | 出处 |
|---|---|---|
| `ActionInvocation` | Agent 请求的一个外部可观察的副作用。发送之前先记录，最终以 `CONFIRMED` 或 `NOT_APPLIED` 结束。 | 支柱 05、06 |
| `Attempt` | 一个 Worker 对 `TaskExecution` 的一次认领，由 `generation` 做 fencing。已经结束的尝试不会被复活。 | 支柱 05、07 |
| 绑定（Binding） | 从内核里的一个角色，到某个具体技术栈的配置项或 API 的映射。 | [`bindings/`](../bindings/README.md) |
| 黑板（Blackboard） | 多 Agent 发现的 append-only 共享记录。每个键只有一个写者；其他人的写入会被记成 `conflict`。 | 支柱 04 |
| 预算账本（Budget ledger） | 一份共享的、原子的记录。回合数、工具调用、token、沙箱秒数和花费都对它做预留，并在并行 Worker 之间对账。 | 支柱 11 |
| Canary 探针 | 一条已知正确答案的无害输入，注入到生产里，用来测量静默漏报。 | 支柱 12 |
| 能力清单（Capability manifest） | 摘要钉死的声明，写明一个工具的 `effect`、`reads_sensitivity`、`egress` 和 `returns_untrusted`。 | 支柱 09 |
| `Case` | 一次运行所处理的权威领域对象。聊天附着在它上面，不得绕过它的状态机去改它。 | [四平面模型](four-plane-and-tradeoffs.zh.md) |
| Confused deputy | 一种威胁模型：模型手里握着权限，攻击者控制的内容诱导它滥用这份权限。 | 支柱 10 |
| 上下文车道（Context lane） | 上下文窗口的一个分区，有自己的权威性和留存规则。 | 支柱 02 |
| 决策卡（Decision card） | 固定五个字段的审批视图：精确动作、受影响资产、关联证据、回滚路径、不作为的后果。 | 支柱 04 |
| Fencing token（`generation`） | 每次新租约都会增大的一个数。每一次状态写入都必须带上当前值，过期 Worker 的写入因此被拒绝。 | 支柱 07 |
| Grant | 控制面为一次动作签发的、有范围的已签名授权，绑定到该动作的规范参数哈希。 | 支柱 10 |
| HITL | Human in the loop：运行继续之前，由人来决定、补充输入或评审。 | 支柱 04 |
| 幂等键（Idempotency key） | 由 `(task_id, step_id, canonical_args_hash)` 派生的确定性键。它只给同一个提议的重试去重，别的不管。 | 支柱 06 |
| 演示（Illustration） | 走一遍词汇表里某一条路径的本地程序。它不是探针，也不表明某个部署成立。 | [`examples/ticket_workflow.py`](../examples/ticket_workflow.py) |
| 租约（Lease） | 对任务的一次有时限的认领，靠心跳续期，并以状态存储的时钟为准。 | 支柱 07 |
| `MemoryClaim` | 带信任状态（`unverified`、`observed`、`validated`、`deprecated`）的长期记忆记录。它只提供建议，不得覆盖权威状态。 | 支柱 02 |
| Outbox 与 inbox | Outbox：与业务状态写在同一个本地事务里、事后再发布的事件行。Inbox：消费者一侧按 `event_id` 去重。 | 支柱 07 |
| PDP 与 PEP | 策略决策点负责做决定，并且失败即关闭；策略执行点只执行已经决定的事。 | 支柱 10 |
| `PlanVersion` | 计划的一个不可变修订。重新规划会生成新版本，不会改写旧版本。 | 支柱 05 |
| 探针（Probe） | 可执行、无依赖的检查，回答 `PASS`、`FAIL` 或 `UNKNOWN`。 | [`probes/`](../probes/README.md) |
| 对账（Reconciliation） | 对外部系统做一次独立的读取，先确定副作用到底有没有生效，再决定是否重试。 | 支柱 06 |
| 驻留态（Resting state） | 不是终态、而且必须离开的状态：它有负责人和期限。`CHECKPOINTED`、`CANCELLING`、`RESULT_UNKNOWN`、`RECONCILING` 和 `ESCALATED` 都是驻留态。 | 支柱 05 |
| `RESULT_UNKNOWN` | 请求已经发出、结果没有观测到的副作用所处的状态。它要去对账；不得盲目重试，也不得算作成功。 | 支柱 05、06 |
| 橡皮图章率（Rubber-stamp rate） | 几乎没有停留时间就给出的批准所占的比例。比例高说明治理失败，不能当作有人监督的证据。 | 支柱 04 |
| `safety_epoch` | 带外急停，放在模型循环之外。改变它会撤销授权、停掉排队中和正在运行的工作、收紧出站、隔离被投毒的记忆，并保全证据。 | 支柱 06、10 |
| `SecretRef` | 对密钥的不透明引用，在工作负载边界之内解析。密钥本身不进入 Prompt、日志或回执。 | 支柱 10 |
| 溢出落盘（Spillover） | 把过大的工具输出移到存储里，只给模型一个可以按字节切片回读的引用。 | 支柱 02、09 |
| 污点（Taint） | 一个标记，记录会话读过敏感数据，或者内容是不可信的。出站限制由它驱动。 | 支柱 10 |
| `TaskEnvelope` | 子 Agent 起步时拿到的自包含任务说明：范围、约束、既有决策和停止条件，不带父级的对话记录。 | 支柱 04 |
| `TaskExecution` | 一个计划任务的一次逻辑执行。它跨越多次尝试存在，并持有最终结果。 | 支柱 05 |
| 时间与预算总账 | 把时间上限和预算集中分类并相互比较的那一处。 | [总账](time-and-budget-ledger.zh.md) |
