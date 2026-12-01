# 快速上手

[English](quickstart.md) | **中文**

用 Python 标准库运行本地工单流程。示例使用内存数据库，全程在本机执行。

```bash
python3 examples/ticket_workflow.py
```

```text
Unauthorized: DENIED
Lost reply: RESULT_UNKNOWN
Independent read: FOUND
Same request again: ALREADY_APPLIED
Tickets written: 1
```

| 发生了什么 | 可以复用什么 |
|---|---|
| 调用方无法写入授权事件范围以外的工单。 | 在服务端绑定主体和范围。参见 [PAT-10-01](../pillars/10-permissions-security-and-secrets.zh.md)。 |
| 写入已经提交，但调用方没有收到结果。 | 保持结果未知，直到独立读取确认回执。参见 [PAT-06-04](../pillars/06-retry-timeout-idempotency.zh.md)。 |
| 重复提交返回已有结果。 | 将请求键绑定到主体与操作意图，拒绝用同一键提交不同内容。参见 [CHK-06-02](../pillars/06-retry-timeout-idempotency.zh.md#CHK-06-02) 和 [CHK-06-04](../pillars/06-retry-timeout-idempotency.zh.md#CHK-06-04)。 |

[示例](../examples/ticket_workflow.py)是上面两处模式的演示。它不是探针，也不是核验项。它在写入提交之后丢掉回执，写入之前没有记下意图。生产适配器仍然要先记下意图，保护回执查询，并针对目标系统自己的重试和授权行为做测试。[`tests/test_ticket_workflow.py`](https://github.com/OpenAgenticSecurity/production-agent-patterns/blob/main/tests/test_ticket_workflow.py) 锁住这条路径。

声明好的配置用探针来检查：

```bash
python3 probes/compaction_threshold.py probes/examples/compaction_threshold.pass.json
python3 probes/capacity_ledger.py probes/examples/capacity_ledger.pass.json
python3 probes/time_budget_ledger.py probes/examples/time_budget_ledger.pass.json
```

接下来可以[按故障查目录](catalog.zh.md)，或[运行配置探针](../probes/README.md)。

## 把模式应用到你的项目

选择一项已有副作用，例如创建工单、发送通知或提交任务。把核验结果放进该项目的 PR 或运行手册。

- **定位故障。** 记录调用方、写入边界和回执来源。从故障目录选出对应的 DEF、PAT 和 CHK，写下超时后调用方实际能知道什么。
- **复现故障。** 在测试环境模拟写入提交后丢失回执。记录调用方看到的状态，核对同一请求重试后的实际写入次数。
- **移植加固。** 在服务端绑定主体、范围和请求键，记录操作意图。当回执丢失时保持 RESULT_UNKNOWN，使用独立且受授权保护的读取核实结果。用同一请求键重试，检查是否只发生一次副作用。
- **记录证据和边界。** 在 PR 中留下失败条件、关联 ID、测试命令、观察结果以及尚未覆盖的条件。只有在你的适配器上验证过的行为才记为通过。

## 按项目风险选下一步

沿着同一项业务操作往下测。只有对应风险出现时，再加入下一种核验。[采用级别](format.zh.md)可以帮助团队确定覆盖范围。

| 触发条件 | 在项目里怎么测 | 应留下的证据 | 参考核验 |
|---|---|---|---|
| 重复请求，或写入结果不明 | 丢弃已提交写入的回执，再用同一请求键重试。 | 核对业务记录只新增一次，且未知期间保留原状态。 | [CHK-06-04](../pillars/06-retry-timeout-idempotency.zh.md#CHK-06-04) |
| 任务开始跨 Worker 或跨重启 | 在一项写入之后、下一步执行之前重启 Worker。 | 核对续跑位置，以及未定论的写入先完成对账。 | [CHK-05-04](../pillars/05-durable-execution.zh.md#CHK-05-04) |
| 开始为真实租户承担费用 | 用测试配置触发一次超预算循环。 | 留下超限后停止的轨迹，以及费用归属。 | [CHK-11-02](../pillars/11-observability-and-debugging.zh.md#CHK-11-02) |
| 准备升级模型、提示或 Harness | 对同一批固定轨迹跑升级前后两次回放。 | 对照工具和状态结果，记录回归和发布判断。 | [CHK-12-01](../pillars/12-evaluation-and-replay.zh.md#CHK-12-01) |

## 本地预览项目站点

```bash
make preview
```

打开 `http://127.0.0.1:4180/`。本地预览与 GitHub Pages 工作流使用同一套静态文件。
