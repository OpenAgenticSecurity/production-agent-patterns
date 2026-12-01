# 支柱 04 — 多 Agent 编排、委派与 HITL

**更新日期**: 2026-11-23
**English**: [04-scheduling-and-multi-agent.md](04-scheduling-and-multi-agent.md)

## 1. Demo 与生产的鸿沟

把同一个底座模型的五个实例丢进自由群聊，很少产生「涌现智能」，产生的是**负涌现**：共享盲区、谄媚式幻觉放大、传话游戏式的细节丢失，以及无界的委派费用。与此同时，幼稚的同步 `ask_human` 会把告警疲劳变成**橡皮图章式审批疲劳**。

## 2. 真实生产翻车现场

- **DEF-04-01 · 分叉子 Agent 烧 token**：嵌套子 Agent 继承完整父记录，反复复制数 MB 历史（已观察到的事故：8 次记录分叉级联在一小时内烧掉约 260M token）。
- **DEF-04-02 · 黑板被静默覆盖**：多个 Worker 自由写同一个共享键，会把互相矛盾的发现盖掉，分歧浮不上来。
- **DEF-04-03 · 审批疲劳**：每天弹出 200 次阻塞式审批，会把操作员训练成 1.5 秒点「批准」——留下一份虚假的人工监督合规记录。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-04-01` | `DEF-04-01` | `CHK-04-01` | `L1` | `single-system` | `durable` | — |
| `PAT-04-02` | `DEF-04-01` | `CHK-04-01` | `L1` | `single-system` | `durable` | `AISVS 9.5.5; ASI07, ASI08` |
| `PAT-04-03` | `DEF-04-02` | `CHK-04-02` `CHK-04-03` | `L2` | `single-system` | `durable` | — |
| `PAT-04-04` | `DEF-04-03` | `CHK-04-04` | `L2` | `single-system` | `durable` | `AISVS 9.2.1, 9.2.2; ASI09` |

```text
Supervisor (no raw multi-MB log tools; sees concise summaries only)
  |-- clean TaskEnvelope (zero parent transcript, explicit scope & stop criteria) --> Sub-Agent A (least-privilege intersection)
  |-- clean TaskEnvelope (bounded fan-out <= N, no nested supervisor spawning)   --> Sub-Agent B (sandbox / telemetry tools)
                                                                                         |
  Append-Only Structured Blackboard (single-writer key ownership; non-owner write => explicit `conflict`)
                                                                                         |
  Deterministic Harness Aggregator (surfaces conclusions + conflicts + unresolved + unverified runs)
```

- **PAT-04-01 · 隔离优于群聊**：子 Agent 从干净的 `TaskEnvelope` 起步，不继承主管的完整聊天历史。把原始的高容量日志 / 沙箱工具只放在专家子 Agent 上，主管的注意力保持不被污染。代价是上下文缺失：信封必须带上子 Agent 需要的全部约束和既有决策；彼此依赖中间决策的子任务，应该放在同一条上下文里，而不是拆给不同 Agent。
- **PAT-04-02 · 严格的委派拓扑**：只允许显式团队名册；禁止主管递归孵化主管；执行硬性扇出上限；子级工具与数据权限取父范围与子范围的**交集**。
- **PAT-04-03 · 把分歧留下来以便证伪**：使用单写者键所有权的 append-only 黑板；把冲突主张记成显式 `conflict` 事件，并用外部工具 / 沙箱证据裁决，禁止多数表决。
- **PAT-04-04 · 对抗审批疲劳的 HITL**：
  - 只在不可逆或爆炸半径很大的动作上打断人；把审批从聊天里抽到带 SLA 和升级路径的异步工作队列（`decision` / `input` / `review` / `notification`）。
  - 渲染一张 **15 秒决策卡**，固定回答五个字段：精确动作、受影响资产（爆炸半径）、关联证据、回滚路径、不作为的后果。
  - 把**橡皮图章率**（例如停留 `<2s` 且批准率 `100%`）当作治理失败信号来监控。

## 4. 上线自检清单

- [ ] **CHK-04-01** 子 Agent 的 Prompt 自包含（`TaskEnvelope`），并显式禁止嵌套孵化子 Agent。
- [ ] **CHK-04-02** 黑板写入执行单写者所有权，分歧时发出 `conflict`；外部不可信数据不能直接写决策。
- [ ] **CHK-04-03** 最终报告确定性地包含委派账本里的未决项和未核验运行。
- [ ] **CHK-04-04** HITL 审批卡展示爆炸半径与回滚路径，并记录审阅停留时间。

## 5. 诚实边界（`does_not_prove`）

如果一条干净的上下文就能可靠完成任务，再拆成多个 Agent 只会增加延迟和协调开销，回报为负。
