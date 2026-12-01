# 目录——缺陷、加固、核验

**English**: [catalog.md](catalog.md)

本文件由 `scripts/build_catalog.py` 根据支柱文件生成。请勿手工编辑；运行 `make catalog` 重新生成。
同一份数据以 [`catalog.json`](../catalog.json) 的形式提供给工具使用。各列取值的定义见 [format.zh.md](format.zh.md)。

## 1. 从缺陷出发

### 支柱 01 — [Agent Runtime（执行循环、工具调用、流式传输与会话）](../pillars/01-agent-runtime.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-01-01` | 静默 `EMPTY_RESPONSE` 卡死 | `PAT-01-03` | `CHK-01-02` |
| `DEF-01-02` | GZip 中间件堵死 SSE | `PAT-01-04` | `CHK-01-01` |
| `DEF-01-03` | 模型升级带来的协议漂移 | `PAT-01-02` | `CHK-01-02` |
| `DEF-01-04` | 异步客户端泄漏 | `PAT-01-05` | `CHK-01-04` |

### 支柱 02 — [上下文与状态管理](../pillars/02-context-and-state.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-02-01` | 写死的压缩阈值适得其反 | `PAT-02-03` `PAT-02-04` | `CHK-02-01` `CHK-02-06` |
| `DEF-02-02` | 扁平 Prompt 里信任边界坍塌 | `PAT-02-01` `PAT-02-02` | `CHK-02-02` `CHK-02-04` |
| `DEF-02-03` | 会话日志失控与精确计算失败 | `PAT-02-05` `PAT-02-06` | `CHK-02-03` `CHK-02-07` |

### 支柱 03 — [任务队列与 Worker（并发、连接池与优雅退出）](../pillars/03-task-queue-and-workers.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-03-01` | 空闲系统过载 | `PAT-03-04` `PAT-11-04` | `CHK-03-02` `CHK-03-04` |
| `DEF-03-02` | 连接池算术溢出 | `PAT-03-02` | `CHK-03-01` |
| `DEF-03-03` | 事件循环饿死与过早 SIGKILL | `PAT-03-03` `PAT-03-06` | `CHK-03-06` `CHK-03-03` |
| `DEF-03-04` | 启动期安装拖慢冷启动 | `PAT-08-05` | `CHK-08-08` |

### 支柱 04 — [多 Agent 编排、委派与 HITL](../pillars/04-scheduling-and-multi-agent.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-04-01` | 分叉子 Agent 烧 token | `PAT-04-01` `PAT-04-02` | `CHK-04-01` |
| `DEF-04-02` | 黑板被静默覆盖 | `PAT-04-03` | `CHK-04-02` `CHK-04-03` |
| `DEF-04-03` | 审批疲劳 | `PAT-04-04` | `CHK-04-04` |

### 支柱 05 — [Durable Execution（检查点、恢复与回放）](../pillars/05-durable-execution.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-05-01` | 浏览器断开杀死后台工作 | `PAT-05-06` | `CHK-05-01` |
| `DEF-05-02` | 飞行中的计划丢失 | `PAT-05-01` `PAT-05-02` `PAT-05-05` `PAT-05-07` | `CHK-05-05` `CHK-05-02` `CHK-05-04` `CHK-05-07` |
| `DEF-05-03` | 子任务变成孤儿 | `PAT-05-08` | `CHK-05-03` |

### 支柱 06 — [Retry、Timeout、幂等与爆炸半径控制](../pillars/06-retry-timeout-idempotency.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-06-01` | 幼稚的循环熔断误杀合法运行 | `PAT-06-05` | `CHK-06-03` |
| `DEF-06-02` | 超时链倒置 | `PAT-06-01` | `CHK-06-01` |
| `DEF-06-03` | 软超时被吞掉 | `PAT-06-07` | `CHK-06-07` |
| `DEF-06-04` | 对 `RESULT_UNKNOWN` 盲目重试 | `PAT-05-05` `PAT-06-03` `PAT-06-04` | `CHK-05-04` `CHK-06-04` `CHK-06-02` |

### 支柱 07 — [分布式状态与一致性（Lease、Fencing 与 Outbox）](../pillars/07-distributed-state-and-consistency.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-07-01` | 并行工具调用下的事件循环死锁 | `PAT-07-07` | `CHK-07-03` |
| `DEF-07-02` | 僵尸 Worker 脑裂 | `PAT-07-01` `PAT-07-02` | `CHK-07-02` `CHK-07-01` |
| `DEF-07-03` | 游标过早前移导致事件静默丢失 | `PAT-07-06` | `CHK-07-07` |
| `DEF-07-04` | 运行时变更 schema | `PAT-07-05` | `CHK-07-01` `CHK-07-04` |

### 支柱 08 — [Sandbox 与执行环境](../pillars/08-sandbox-and-execution-env.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-08-01` | 按引擎包一层 MCP 导致胶水爆炸 | `PAT-08-01` | `CHK-08-01` `CHK-08-04` |
| `DEF-08-02` | 逐命令新建 SSH 卡死 | `PAT-08-04` | `CHK-08-07` |
| `DEF-08-03` | non-root 只是幻觉 | `PAT-08-02` | `CHK-08-02` `CHK-08-03` `CHK-08-04` |
| `DEF-08-04` | 沙箱变成横向移动跳板 | `PAT-08-02` | `CHK-08-02` `CHK-08-03` `CHK-08-04` |

### 支柱 09 — [工具基础设施与 MCP（对 Agent 友好的 ABI）](../pillars/09-tool-infrastructure-and-mcp.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-09-01` | 裸 REST 倾倒撑爆预算 | `PAT-09-01` `PAT-09-06` | `CHK-09-05` `CHK-09-06` |
| `DEF-09-02` | 数 MB 的脏响应 | `PAT-09-02` | `CHK-09-02` |
| `DEF-09-03` | 机器堆栈把 Agent 困在重试里 | `PAT-09-03` | `CHK-09-03` |
| `DEF-09-04` | 按名字子串判定只读会被绕过 | `PAT-09-04` | `CHK-09-01` `CHK-09-04` |

### 支柱 10 — [权限、安全与 Secrets（Confused Deputy 防御）](../pillars/10-permissions-security-and-secrets.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-10-01` | 只读工具外泄 | `PAT-10-02` | `CHK-10-02` |
| `DEF-10-02` | 完全不用出站工具的外泄 | `PAT-10-02` | `CHK-10-02` |
| `DEF-10-03` | 模型提供的租户 / 目标 IDOR | `PAT-10-01` | `CHK-10-01` `CHK-10-04` |
| `DEF-10-04` | 安全守卫是死的（数据活性缺陷） | `PAT-10-05` | `CHK-10-06` |
| `DEF-10-05` | Prompt 框定被绕过与 ReDoS | `PAT-10-04` | `CHK-10-05` |

### 支柱 11 — [可观测性、调试与费用治理](../pillars/11-observability-and-debugging.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-11-01` | 遥测静默与费用失明 | `PAT-11-01` `PAT-11-02` | `CHK-11-01` `CHK-11-04` `CHK-11-02` |
| `DEF-11-02` | 告警风暴打穿预算 | `PAT-11-02` | `CHK-11-02` |
| `DEF-11-03` | 看起来像真的假仪表盘 | `PAT-11-03` | `CHK-11-03` |
| `DEF-11-04` | 供应商回退时的静默降级 | `PAT-11-03` | `CHK-11-03` |

### 支柱 12 — [Evaluation、Replay 与安全自学习](../pillars/12-evaluation-and-replay.zh.md)

| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |
|---|---|---|---|
| `DEF-12-01` | 更强的模型造成生产回退 | `PAT-12-04` | `CHK-12-01` |
| `DEF-12-02` | 指标被博弈 | `PAT-12-02` | `CHK-12-02` |
| `DEF-12-03` | 反馈投毒 | `PAT-12-05` | `CHK-12-03` |

## 2. 按级别列出的模式

### 级别 L1 (30)

| 模式 | 加固做法 | 证据 | 耐久性 | 核验项 | 绑定 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-01-01` | 推理与执行分离 | `single-system` | `durable` | `CHK-01-03` | — | — |
| `PAT-01-02` | 在一层薄适配器里收口供应商差异 | `single-system` | `durable` | `CHK-01-02` | — | — |
| `PAT-01-03` | 显式处理 `EMPTY_RESPONSE` | `single-system` | `model-dependent` | `CHK-01-02` | — | — |
| `PAT-01-04` | 按响应类型流式输出 | `single-system` | `durable` | `CHK-01-01` | — | — |
| `PAT-01-05` | 客户端生命周期有明确所有者 | `single-system` | `durable` | `CHK-01-04` | [python](../bindings/python.md) | — |
| `PAT-02-01` | 六车道上下文模型（禁止坍缩成一条扁平序列） | `single-system` | `durable` | `CHK-02-02` `CHK-02-04` | — | `AISVS 2.1.6, 9.3.6; ASI01` |
| `PAT-02-02` | 权威性跟着内容走 | `single-system` | `durable` | `CHK-02-02` | — | `ASI01` |
| `PAT-02-03` | 压缩阈值由窗口推导，禁止写成常量 | `single-system` | `durable` | `CHK-02-01` | — | — |
| `PAT-02-04` | 工具输出 3 级降级 | `single-system` | `durable` | `CHK-02-06` | — | — |
| `PAT-02-05` | 按字节精确溢出 | `single-system` | `durable` | `CHK-02-03` | — | — |
| `PAT-02-06` | 精确计算外移 | `single-system` | `durable` | `CHK-02-07` | — | — |
| `PAT-03-06` | 事件循环上不做阻塞 I/O | `single-system` | `durable` | `CHK-03-03` | [python](../bindings/python.md) | — |
| `PAT-04-01` | 隔离优于群聊 | `single-system` | `durable` | `CHK-04-01` | — | — |
| `PAT-04-02` | 严格的委派拓扑 | `single-system` | `durable` | `CHK-04-01` | — | `AISVS 9.5.5; ASI07, ASI08` |
| `PAT-05-06` | 把 UI 连接和执行解开 | `single-system` | `durable` | `CHK-05-01` | — | — |
| `PAT-06-02` | 客户端不许无界 | `single-system` | `durable` | `CHK-06-05` | [python](../bindings/python.md) | — |
| `PAT-06-05` | 感知参数的分级循环熔断 | `single-system` | `durable` | `CHK-06-03` | — | `AISVS 9.1.2` |
| `PAT-08-01` | 用统一的 Profile 沙箱替代沉重的定制 MCP 引擎 | `single-system` | `durable` | `CHK-08-01` `CHK-08-04` | — | — |
| `PAT-08-02` | 加固的容器基线 | `single-system` | `durable` | `CHK-08-02` `CHK-08-03` `CHK-08-04` | [docker](../bindings/docker.md) [kubernetes](../bindings/kubernetes.md) | `AISVS 9.3.1; ASI05` |
| `PAT-08-05` | 依赖只在构建期安装 | `single-system` | `durable` | `CHK-08-08` | — | — |
| `PAT-09-01` | 分层工具 ABI（固定原语 + 受控沙箱 + 结晶） | `single-system` | `durable` | `CHK-09-05` | — | — |
| `PAT-09-02` | 每次工具调用都走洋葱中间件 | `single-system` | `durable` | `CHK-09-02` | — | `AISVS 10.4.1, 10.4.5` |
| `PAT-09-03` | 让错误对 Agent 可操作 | `single-system` | `durable` | `CHK-09-03` | — | — |
| `PAT-09-06` | 工具表面硬上限 | `single-system` | `model-dependent` | `CHK-09-06` | — | — |
| `PAT-10-01` | 服务端绑定身份、衰减委托与不透明 `SecretRef` | `single-system` | `durable` | `CHK-10-01` `CHK-10-04` | — | `AISVS 9.4.1, 9.5.2, 9.5.3, 9.5.4; ASI03` |
| `PAT-10-04` | 有界的结构化解析 | `single-system` | `durable` | `CHK-10-05` | — | — |
| `PAT-11-01` | 端到端关联 trace 与不可变 LLM 快照 | `single-system` | `durable` | `CHK-11-01` `CHK-11-04` | — | — |
| `PAT-11-02` | 三层硬预算围栏（跨并行 Worker 预留并对账） | `single-system` | `durable` | `CHK-11-02` | — | `AISVS 9.1.2; ASI08` |
| `PAT-11-03` | 降级必须可观察（禁止伪造零） | `single-system` | `durable` | `CHK-11-03` | — | — |
| `PAT-12-01` | 分层评测策略 | `single-system` | `durable` | `CHK-12-01` | — | — |

### 级别 L2 (41)

| 模式 | 加固做法 | 证据 | 耐久性 | 核验项 | 绑定 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-02-07` | 持久记忆与数据生命周期治理 | `single-system` | `durable` | `CHK-02-05` | — | `AISVS 8.1.1, 8.1.3, 8.3.3; ASI06` |
| `PAT-03-01` | 按负载拆专用队列 | `single-system` | `durable` | `CHK-03-05` | [celery](../bindings/celery.md) | — |
| `PAT-03-02` | 乘数型容量总账（用契约测试钉死） | `single-system` | `durable` | `CHK-03-01` | [postgresql](../bindings/postgresql.md) [sqlalchemy](../bindings/sqlalchemy.md) | — |
| `PAT-03-03` | 优雅退出与探针分离 | `single-system` | `durable` | `CHK-03-06` | [kubernetes](../bindings/kubernetes.md) | — |
| `PAT-03-04` | 让空闲系统保持安静 | `single-system` | `durable` | `CHK-03-02` `CHK-03-04` | [celery](../bindings/celery.md) | — |
| `PAT-03-05` | Worker 启动失败即关闭 | `single-system` | `durable` | `CHK-03-07` | [celery](../bindings/celery.md) | — |
| `PAT-04-03` | 把分歧留下来以便证伪 | `single-system` | `durable` | `CHK-04-02` `CHK-04-03` | — | — |
| `PAT-04-04` | 对抗审批疲劳的 HITL | `single-system` | `durable` | `CHK-04-04` | — | `AISVS 9.2.1, 9.2.2; ASI09` |
| `PAT-05-01` | 显式持久化的执行层级 | `single-system` | `durable` | `CHK-05-05` | — | — |
| `PAT-05-02` | 一等公民的耐久状态机（每层一台） | `derived` | `durable` | `CHK-05-02` | — | — |
| `PAT-05-03` | 终态是结果，驻留态是义务 | `derived` | `durable` | `CHK-05-02` | — | — |
| `PAT-05-04` | 一个可观察的副作用对应一条调用记录 | `derived` | `durable` | `CHK-05-06` | — | — |
| `PAT-05-05` | 先记日志再产生副作用，续跑以日志为准 | `derived` | `durable` | `CHK-05-04` | — | — |
| `PAT-05-07` | 计划修订不可变 | `single-system` | `durable` | `CHK-05-07` | — | — |
| `PAT-05-08` | 截止时间与取消要向下传播 | `single-system` | `durable` | `CHK-05-03` | — | — |
| `PAT-05-09` | 先回滚，再写失败 | `single-system` | `durable` | `CHK-05-08` | [sqlalchemy](../bindings/sqlalchemy.md) | — |
| `PAT-06-01` | 把时间与预算总账写成契约测试 | `derived` | `durable` | `CHK-06-01` | [celery](../bindings/celery.md) | `AISVS 9.1.1` |
| `PAT-06-03` | 先分类再重试，重试只有一个主人 | `derived` | `durable` | `CHK-06-04` | — | — |
| `PAT-06-04` | 变更类操作遇到 `RESULT_UNKNOWN` 时禁止盲目重试 | `single-system` | `durable` | `CHK-06-02` `CHK-06-04` | — | — |
| `PAT-06-06` | 三层爆炸半径治理 | `single-system` | `durable` | `CHK-06-06` | — | `AISVS 9.1.1, 9.2.3, 9.2.4, 9.6.3; ASI08` |
| `PAT-06-07` | 软超时信号必须能走到清理逻辑 | `single-system` | `durable` | `CHK-06-07` | [celery](../bindings/celery.md) | — |
| `PAT-07-01` | Lease + Heartbeat + 单调 Fencing Token（`generation`） | `single-system` | `durable` | `CHK-07-02` | — | — |
| `PAT-07-02` | 每个领域对象只有一个执行所有者 | `single-system` | `durable` | `CHK-07-01` | [postgresql](../bindings/postgresql.md) | — |
| `PAT-07-03` | 本地事务 + Outbox / 幂等 Inbox，替代 2PC | `single-system` | `durable` | `CHK-07-05` | — | — |
| `PAT-07-04` | 热存储与冷存储分离 | `single-system` | `durable` | `CHK-07-06` | — | — |
| `PAT-07-05` | 单一 schema 权威 | `single-system` | `durable` | `CHK-07-01` `CHK-07-04` | [postgresql](../bindings/postgresql.md) [sqlalchemy](../bindings/sqlalchemy.md) | — |
| `PAT-07-06` | 游标只在副作用成功之后前移 | `single-system` | `durable` | `CHK-07-07` | — | — |
| `PAT-07-07` | 锁和事务不得跨越远程调用 | `single-system` | `durable` | `CHK-07-03` | [postgresql](../bindings/postgresql.md) | — |
| `PAT-08-03` | 隔离级别取决于跑的是什么，不取决于方便与否 | `derived` | `durable` | `CHK-08-06` | — | `AISVS 9.3.1; ASI05` |
| `PAT-08-04` | 长路径传输要能扛住 | `single-system` | `durable` | `CHK-08-07` | [openssh](../bindings/openssh.md) [python](../bindings/python.md) | — |
| `PAT-08-06` | 会话绑定与工作区对账 | `single-system` | `durable` | `CHK-08-09` | — | — |
| `PAT-08-07` | 共享缓存按信任边界分区 | `single-system` | `durable` | `CHK-08-05` | — | — |
| `PAT-09-04` | 默认取最严值的签名清单 | `derived` | `durable` | `CHK-09-01` `CHK-09-04` | — | `AISVS 9.2.3, 9.3.3, 9.3.4, 10.4.8; ASI02, ASI04` |
| `PAT-09-05` | 按协议区分的 MCP / A2A 授权 | `single-system` | `durable` | `CHK-09-04` | — | `ASI03` |
| `PAT-10-02` | 感知污点的读写与出站分离 | `single-system` | `durable` | `CHK-10-02` | — | `AISVS 2.1.2, 9.3.5; ASI01` |
| `PAT-10-03` | 原子的一次性批准与带外遏制 | `single-system` | `durable` | `CHK-10-01` `CHK-10-03` | — | `AISVS 9.2.1, 9.2.8, 9.6.3; ASI10` |
| `PAT-10-05` | 核验守卫的数据活性 | `single-system` | `durable` | `CHK-10-06` | — | — |
| `PAT-11-04` | 预发空闲健全性审计 | `single-system` | `durable` | `CHK-03-04` | — | — |
| `PAT-12-02` | 三角制衡、对抗 Goodhart 的指标 | `single-system` | `durable` | `CHK-12-02` | — | — |
| `PAT-12-03` | 区分 `pass@k` 与一致性 `pass^k`，并保持留出集 | `single-system` | `durable` | `CHK-12-04` | — | — |
| `PAT-12-04` | 每一次行为组件变更都按高风险发布处理 | `single-system` | `durable` | `CHK-12-01` | — | — |

### 级别 L3 (1)

| 模式 | 加固做法 | 证据 | 耐久性 | 核验项 | 绑定 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-12-05` | 不对称自学习（把学到的规则当成不可信代码） | `single-system` | `durable` | `CHK-12-03` | — | `AISVS 8.3.3, 9.2.5; ASI06` |

## 3. 覆盖情况

| 度量 | 数量 |
|---|---|
| 缺陷 | 45 |
| 模式 | 72 |
| 核验项 | 73 |
| 没有对应缺陷的模式 | 18 |
| 没有核验项的模式 | 0 |
| 带可执行探针的核验项 | 3 |
| 带技术栈绑定的模式 | 16 |
| 技术栈绑定 | 7 |
| 按证据统计的模式数 `single-system` | 64 |
| 按证据统计的模式数 `replicated` | 0 |
| 按证据统计的模式数 `public` | 0 |
| 按证据统计的模式数 `derived` | 8 |

## 4. 没有观测到缺陷的模式

这些模式的「修复」列里没有缺陷。空缺被记下来，不用其他条目或外部文献补上。

| 模式 | 加固做法 | 级别 | 证据 | 核验项 |
|---|---|---|---|---|
| `PAT-01-01` | 推理与执行分离 | `L1` | `single-system` | `CHK-01-03` |
| `PAT-02-07` | 持久记忆与数据生命周期治理 | `L2` | `single-system` | `CHK-02-05` |
| `PAT-03-01` | 按负载拆专用队列 | `L2` | `single-system` | `CHK-03-05` |
| `PAT-03-05` | Worker 启动失败即关闭 | `L2` | `single-system` | `CHK-03-07` |
| `PAT-05-03` | 终态是结果，驻留态是义务 | `L2` | `derived` | `CHK-05-02` |
| `PAT-05-04` | 一个可观察的副作用对应一条调用记录 | `L2` | `derived` | `CHK-05-06` |
| `PAT-05-09` | 先回滚，再写失败 | `L2` | `single-system` | `CHK-05-08` |
| `PAT-06-02` | 客户端不许无界 | `L1` | `single-system` | `CHK-06-05` |
| `PAT-06-06` | 三层爆炸半径治理 | `L2` | `single-system` | `CHK-06-06` |
| `PAT-07-03` | 本地事务 + Outbox / 幂等 Inbox，替代 2PC | `L2` | `single-system` | `CHK-07-05` |
| `PAT-07-04` | 热存储与冷存储分离 | `L2` | `single-system` | `CHK-07-06` |
| `PAT-08-03` | 隔离级别取决于跑的是什么，不取决于方便与否 | `L2` | `derived` | `CHK-08-06` |
| `PAT-08-06` | 会话绑定与工作区对账 | `L2` | `single-system` | `CHK-08-09` |
| `PAT-08-07` | 共享缓存按信任边界分区 | `L2` | `single-system` | `CHK-08-05` |
| `PAT-09-05` | 按协议区分的 MCP / A2A 授权 | `L2` | `single-system` | `CHK-09-04` |
| `PAT-10-03` | 原子的一次性批准与带外遏制 | `L2` | `single-system` | `CHK-10-01` `CHK-10-03` |
| `PAT-12-01` | 分层评测策略 | `L1` | `single-system` | `CHK-12-01` |
| `PAT-12-03` | 区分 `pass@k` 与一致性 `pass^k`，并保持留出集 | `L2` | `single-system` | `CHK-12-04` |
