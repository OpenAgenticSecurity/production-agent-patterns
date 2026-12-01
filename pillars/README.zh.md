# 生产级 Agent 工程十二大支柱目录

**更新日期**: 2026-11-23
**English**: [README.md](README.md)

每篇支柱文档遵循统一结构：**Demo 与生产的鸿沟 → 真实生产翻车现场 → 规范架构模式与不变量 → 上线自检清单 → 诚实边界（`does_not_prove`）**。

失败模式带 `DEF` 编号，模式带 `PAT` 编号，清单项带 `CHK` 编号；第 3 节以一张把三者连起来的表开头。格式定义见 [docs/format.zh.md](../docs/format.zh.md)；[docs/catalog.zh.md](../docs/catalog.zh.md) 按缺陷和级别索引所有条目。

| # | 支柱 | 解决的核心工程问题 |
|---|---|---|
| 01 | [Agent Runtime](01-agent-runtime.zh.md) | 如何构建可靠的执行循环、流式传输与多模型协议抽象层？ |
| 02 | [上下文与状态管理](02-context-and-state.zh.md) | 如何设计上下文信任车道、动态压缩、溢出落盘与长短期记忆？ |
| 03 | [任务队列与 Worker](03-task-queue-and-workers.zh.md) | 如何管住并发、专用队列、连接池总账与优雅退出？ |
| 04 | [多 Agent 编排与 HITL](04-scheduling-and-multi-agent.zh.md) | 如何在避免群体幻觉与审批疲劳的前提下编排多 Agent 与 HITL？ |
| 05 | [Durable Execution](05-durable-execution.zh.md) | 如何让跨小时 Agent 任务在断网、发版和进程崩溃后无损恢复？ |
| 06 | [Retry、Timeout 与幂等](06-retry-timeout-idempotency.zh.md) | 如何安全处理 `RESULT_UNKNOWN`、参数感知熔断与超时链？ |
| 07 | [分布式状态与一致性](07-distributed-state-and-consistency.zh.md) | 多 Worker 共享任务状态如何防止死锁与过期重试脑裂覆盖？ |
| 08 | [Sandbox 与执行环境](08-sandbox-and-execution-env.zh.md) | 如何安全执行 Shell/代码而不陷入数万行 MCP 胶水地狱？ |
| 09 | [工具基础设施与 MCP](09-tool-infrastructure-and-mcp.zh.md) | 如何按操作系统 ABI 思维设计工具分层、可操作报错与能力清单？ |
| 10 | [权限、安全与 Secrets](10-permissions-security-and-secrets.zh.md) | 如何按 Confused Deputy 模型防御提示注入、只读外泄与凭据泄漏？ |
| 11 | [可观测性与调试](11-observability-and-debugging.zh.md) | 如何做全链路 Trace、按 Case/租户算账熔断并杜绝静默降级？ |
| 12 | [Evaluation 与 Replay](12-evaluation-and-replay.zh.md) | 如何用轨迹回放、三角制衡指标与不对称自学习验证真实提升？ |
