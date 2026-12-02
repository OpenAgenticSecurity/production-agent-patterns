# OpenAgenticSecurity — Production Agent Patterns（生产级 Agent 工程架构指南）

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

[English](README.md) | **中文**

**[从一次写入故障开始，将模式应用到你的项目](docs/quickstart.zh.md)** · [可执行的候选 Assurance 示例](https://github.com/OpenAgenticSecurity/production-agent-patterns/blob/main/examples/ASSURANCE_DEMO.md) · [采用与 Assurance 边界](docs/adoption-and-assurance.zh.md)

这是一份面向自托管 Agent 运行时的工程手册。用它从一个故障找到对应的加固做法，再把核验带回自己的服务。它适用于开始写外部系统、需要跨进程恢复或对真实租户提供服务的团队。

想了解背后的工程取舍，可以读[《Agentic Assurance Engineering》](https://fz.cool/agentic-software-engineering-real-sdlc/)。管理 Coding Agent 如何提交和交付代码，见 [agentic-sdlc](https://github.com/OpenAgenticSecurity/agentic-sdlc)。如果你正在实现或运维 Agent 本身，从上面的快速开始进入，或按[项目分工](docs/companions.zh.md)选择入口。

---

## 为什么需要这个仓库

在这些模式的来源平台里，直接调 LLM API 的代码只占代码库的一小部分，我们的粗略估计是 **5%–10%**。其余是传统软件工程：分布式调度、耐久状态机、上下文分车道隔离、背压、执行沙箱、零信任 Tool Harness、费用硬熔断与防作弊评测。

---

## 适用范围与证据

- **适用**：自己搭建并运维的 Agent 运行时——长时运行、多租户、能对外部系统产生副作用。
- **不是这些模式的来源**：消费级聊天助手、单用户编码助手、语音 Agent，以及浏览器或桌面操作类 Agent。部分内容可以迁移，但没有一条是从它们那里提炼的。
- **证据**：失败模式来自一个安全运营场景下的生产平台（Python 服务、队列 Worker、PostgreSQL、Kubernetes、容器沙箱），标注为「公开报道」的条目除外。没有标注出处的数字，是这一个系统上的观测或估计，不是行业统计。在至少三个独立系统报告之前，每个条目都只是候选（见 [docs/format.zh.md](docs/format.zh.md)）。
- **不变量里不出现技术栈名称**：每篇支柱的第 3 节和第 4 节都用角色名词书写。库、数据库和编排平台的名称只出现在观测到的缺陷和 [bindings/](bindings/README.md) 里；其他技术栈有对应物。
- **是推荐默认做法，不是普适最优解**：每篇支柱给出一个默认做法及其边界（`does_not_prove`）。已知默认做法是用一种代价换另一种代价的地方，支柱正文会写明。
- **和运行时库分开。** 不可信输出封装、MCP 客户端检查、沙箱底座、调用方身份核验，这些库属于别的仓库。它们不在本仓库里。那些仓库里的代码不改变这里的证据等级。

---

## 怎么用

- **从缺陷出发。** [docs/catalog.zh.md](docs/catalog.zh.md) 列出每一个观测到的缺陷，以及修复它的模式和核验修复的检查项。
- **选一个级别。** 在真实数据上试点之前要达到 `L1`，对真实租户产生副作用之前要达到 `L2`，高自治或敌意代码要达到 `L3`。目录列出的是已经分配到该级别的模式；条目少，只说明分配得少，不是说这个级别没多少要求。级别的定义见 [docs/format.zh.md](docs/format.zh.md)。
- **对应到你的技术栈。** 支柱用角色名词表述不变量。[bindings/](bindings/README.md) 说明每个角色在 Celery、SQLAlchemy、PostgreSQL、Kubernetes、Docker、OpenSSH 和 Python 上叫什么，以及哪个默认值会违反它。
- **有探针时再跑探针。** 可执行探针是 [`probes/compaction_threshold.py`](probes/compaction_threshold.py)（`CHK-02-01`）、[`probes/capacity_ledger.py`](probes/capacity_ledger.py)（`CHK-03-01`）和 [`probes/time_budget_ledger.py`](probes/time_budget_ledger.py)（`CHK-06-01`）。它们回答 `PASS`、`FAIL` 或 `UNKNOWN`，`UNKNOWN` 不会被当成 `PASS`。其余 `CHK` 是支柱里的步骤，不是可执行探针。
- **读演示。** [`examples/ticket_workflow.py`](examples/ticket_workflow.py) 在内存库里走一遍 `PAT-10-01` 和 `PAT-06-04`。[docs/quickstart.zh.md](docs/quickstart.zh.md) 写明这条路径不做什么。它不是探针。
- **交给 Agent。** [`catalog.json`](catalog.json) 带有每个条目及其元数据；[`llms.txt`](llms.txt) 把编码 Agent 引到该读的文件。

---

## 十二大工程支柱速查

| # | 支柱 | Demo 级常见翻车 | 推荐默认做法 |
|---|---|---|---|
| **01** | [Agent Runtime](pillars/01-agent-runtime.zh.md) | 裸 ReAct 循环在 `EMPTY_RESPONSE`、GZip 缓冲 SSE 或模型协议变化时崩溃 | 推理/执行分层、SSE 绕过 GZip、Provider 协议差异收口至中间层、参数归一化 |
| **02** | [上下文与状态管理](pillars/02-context-and-state.zh.md) | 扁平 Prompt 把外部日志与权威策略混为一谈；写死 8K 压缩裁掉刚拿到的工具结果 | 带独立不可信车道的上下文分车道、由窗口推导的压缩阈值、大结果溢出落盘+按字节切片回读 |
| **03** | [任务队列与 Worker](pillars/03-task-queue-and-workers.zh.md) | `<60s` 定时任务空载打爆结果库；连接池乘数打满 PG；`async def` 阻塞事件循环 | 按业务拆专用队列、连接池与超时不等式单测、空载存在性探针、优雅退出链 |
| **04** | [多 Agent 编排与 HITL](pillars/04-scheduling-and-multi-agent.zh.md) | 群聊多 Agent 同源共振制造群体幻觉；`ask_human` 演变成橡皮图章审批疲劳 | 干净 `TaskEnvelope` 隔离、最小权限交集、Append-Only 单写者黑板、15 秒 HITL 决策卡 |
| **05** | [Durable Execution](pillars/05-durable-execution.zh.md) | 规划与执行态活在单次进程内存里，浏览器断开或重启即丢失 | 不可变持久化对象（`PlanVersion -> PlanTask -> Execution -> Attempt`）+ 分层状态机与步骤日志 |
| **06** | [Retry、Timeout 与幂等](pillars/06-retry-timeout-idempotency.zh.md) | 外部写操作返回 `RESULT_UNKNOWN` 后盲目重试引发重复变更；按 `tool_id` 熔断误杀正常多步 | 先记意图再发请求、幂等键 + 只读 read-after-write 对账、`(tool, args_hash)` 参数感知熔断、统一的时间与预算总账 |
| **07** | [分布式状态与一致性](pillars/07-distributed-state-and-consistency.zh.md) | 跨远程 `await` 持有同步行锁引发死锁；超时旧 Worker 醒来覆盖新状态 | Lease + Heartbeat + Fencing Token、单执行所有者、本地事务 + Outbox/幂等 Inbox 替代 2PC |
| **08** | [Sandbox 与执行环境](pillars/08-sandbox-and-execution-env.zh.md) | 重型引擎走 MCP 堆积数万行胶水；逐命令新建 SSH 卡死；`0644` token 令 non-root 失效 | 统一可配置 Profile 沙箱、按信任分级隔离、持久复用连接、不可变镜像 + 只读根文件系统、丢弃全部 capability + 出网隔离 |
| **09** | [工具基础设施与 MCP](pillars/09-tool-infrastructure-and-mcp.zh.md) | 200 个裸 REST 撑爆工具预算；机器堆栈让 Agent 原地撞墙；按工具名子串判只读被绕过 | 按 OS ABI 分层原语 + 沙箱出口、洋葱中间件、对 AI 可操作的报错提示、默认取最严值的签名清单 |
| **10** | [权限、安全与 Secrets](pillars/10-permissions-security-and-secrets.zh.md) | 间接注入靠“内部读+联网读”外泄数据；信任模型入参 `tenant_id` 造成 IDOR | 默认把 LLM 当 Confused Deputy：服务端硬绑定身份与 `SecretRef`、高密会话禁出网、PDP/PEP + `safety_epoch` 急停 |
| **11** | [可观测性与调试](pillars/11-observability-and-debugging.zh.md) | 多 Agent 扇出费用暴涨 50–100 倍；`?? 0` 掩盖统计缺口与数据断流 | 全链路 Trace/快照、按 Case/租户多维硬预算、禁止静默降级（`null + reason`）、空载巡检 |
| **12** | [Evaluation 与 Replay](pillars/12-evaluation-and-replay.zh.md) | 公开静态基准污染饱和；单一指标遭 Goodhart's Law 反噬；自学习被反馈投毒 | 动态轨迹回放 + 人工改判、三角制衡指标（效率 × Reopen/改判 × Canary 真值）、自学习权限不对称 |

---

## 横切架构总纲

阅读 [四平面模型与关键架构取舍](docs/four-plane-and-tradeoffs.zh.md) 了解贯穿 12 大支柱的底层取舍：
- **四平面分离**（控制面 · 执行面 · 事实面 · 认知面）与写权威边界
- **Object / Workflow-First** 优于 Chat-First
- **厚做 vs 薄做**：面对 3–6 个月底座模型跃迁，哪些资产复利最高、哪些必须随时敢删
- **Day-0 到 Day-30 冷启动节奏**：先打穿一条 Golden Path，切忌早期过度抽象

设置任何超时、重试次数、租约或退出宽限期之前，先读[时间与预算总账](docs/time-and-budget-ledger.zh.md)。它把支柱 03、05、06、07、11 里的时间上限和预算放到一处，并说明它们之间该怎么比较。

另有两页参考适用于全仓：[条目格式与词汇表](docs/format.zh.md)定义编号、级别、证据等级和耐久性标签；[术语表](docs/glossary.zh.md)为每个术语给出唯一的定义。

---

## 本地仓库校验

```bash
make check   # structure, bilingual parity, neutrality, hygiene, generated files
make test    # unit tests for the checker, the generator, the probes and the site
make preview # static site, same files as the Pages workflow, at http://127.0.0.1:4180/
```
