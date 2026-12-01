# 支柱 03 — 任务队列与 Worker（并发、连接池与优雅退出）

**更新日期**: 2026-11-23
**English**: [03-task-queue-and-workers.md](03-task-queue-and-workers.md)

## 1. Demo 与生产的鸿沟

AI 写的后端能在 P50 规模（几个事件、几十行数据、几十秒）下通过单测，到了生产的 P99 并发和**乘数型资源总账**上就会塌掉。这些总账不会出现在任何一个单文件 diff 里。

## 2. 真实生产翻车现场

- **DEF-03-01 · 空闲系统过载**：周期短于 60 秒的 beat 任务打开认领事务并往结果后端写行，即使用户数为零，也会打满 DB / Redis。
- **DEF-03-02 · 连接池算术溢出**：增加 Worker 副本时若不重算 `sum(processes * (pool_size + max_overflow)) * rollout_factor`，滚动发布期间会耗尽 PostgreSQL `max_connections`。
- **DEF-03-03 · 事件循环饿死与过早 SIGKILL**：`async def` 里的同步 DB / Redis 调用会冻住并发请求；Kubernetes 默认 30 秒的 `terminationGracePeriodSeconds` 会在每次发布时把还在跑长任务的 Agent Worker 直接 SIGKILL。
- **DEF-03-04 · 启动期安装拖慢冷启动**：在容器入口里跑 `uv run` / `pip` 会给冷启动加上数分钟，网络抖动时直接失败。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-03-01` | — | `CHK-03-05` | `L2` | `single-system` | `durable` | — |
| `PAT-03-02` | `DEF-03-02` | `CHK-03-01` | `L2` | `single-system` | `durable` | — |
| `PAT-03-03` | `DEF-03-03` | `CHK-03-06` | `L2` | `single-system` | `durable` | — |
| `PAT-03-04` | `DEF-03-01` | `CHK-03-02` `CHK-03-04` | `L2` | `single-system` | `durable` | — |
| `PAT-03-05` | — | `CHK-03-07` | `L2` | `single-system` | `durable` | — |
| `PAT-03-06` | `DEF-03-03` | `CHK-03-03` | `L1` | `single-system` | `durable` | — |

- **PAT-03-01 · 按负载拆专用队列**：把长时 Agent 作业、交互式 API、消息 / webhook，以及受治理的控制循环放到不同队列，慢的 Agent 运行不得饿死交互流量。
- **PAT-03-02 · 乘数型容量总账（用契约测试钉死）**：
  ```text
  sum(processes * max_connections_per_process) * rollout_factor <= headroom * db_max_connections
  ```
  `max_connections_per_process` 是连接池大小加上允许的溢出量。`headroom`（例如 0.7）给迁移、管理会话和其他客户端留出余量。`rollout_factor` 计入发布期间同时存活的新旧副本。
- **PAT-03-03 · 优雅退出与探针分离**：
  - 用启动探针覆盖慢启动；存活探针要轻量（心跳文件，禁止沉重的数据库或 broker 探测）；就绪探针决定是否接流量。
  - 让终止信号直接送到服务进程，中间不隔着 shell 包装，并保持 `termination_grace >= pre_stop + uninterruptible_step + margin`。不要按最长任务来定宽限期：比宽限期更长的任务必须做检查点，并由带 fencing 的继任者续跑（支柱 05 和 07；见[时间与预算总账](../docs/time-and-budget-ledger.zh.md)的 R4）。
- **PAT-03-04 · 让空闲系统保持安静**：频率高于每分钟一次的定时任务，必须先做轻量只读的存在性探针，再开写事务；无事可做时不得写入结果记录；上游写入器关闭时，把失去上游的调度一并关掉。
- **PAT-03-05 · Worker 启动失败即关闭**：在消费任何一条队列消息之前，核验单租户 / 多租户模式以及当前的 schema 迁移版本；Worker 处理过一定数量的任务或内存增长到上限后就回收。
- **PAT-03-06 · 事件循环上不做阻塞 I/O**：同步的数据库、缓存或 HTTP 调用不得跑在异步处理函数里；改用异步客户端，或把调用移出事件循环。

## 4. 上线自检清单

- [ ] **CHK-03-01** 契约测试断言完整的跨进程 DB 连接池总账。探针：[`probes/capacity_ledger.py`](../probes/capacity_ledger.py)。
- [ ] **CHK-03-02** 单测断言周期短于 60 秒的任务使用只读探针，并关闭结果存储写入。
- [ ] **CHK-03-03** 静态检查禁止在异步处理函数内使用同步数据库 session。
- [ ] **CHK-03-04** 预发空闲遥测在零流量下检查：数据库、缓存和任务速率必须接近于零。
- [ ] **CHK-03-05** 压测把长时 Agent 作业的队列打满，并证明交互请求仍然达到延迟目标。
- [ ] **CHK-03-06** 退出测试在任务进行到一半时向 Worker 发送终止信号，并证明：信号送到了服务进程，任务在宽限期内做了检查点，并在新的尝试下续跑；同时证明存活探针不依赖数据库或 broker。
- [ ] **CHK-03-07** 面对 schema 迁移版本不对的数据库，或租户模式与配置矛盾时，Worker 启动后拒绝消费任何消息。

## 5. 诚实边界（`does_not_prove`）

队列和连接池预算防止的是本地资源坍塌。跨服务一致性与过期 Worker 覆盖，需要支柱 07。本支柱暂未覆盖准入控制、过载丢弃和租户间公平：专用队列把负载分开，但并不给它们设上界。
