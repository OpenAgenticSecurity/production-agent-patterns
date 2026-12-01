# 支柱 07 — 分布式状态与一致性（Lease、Fencing 与 Outbox）

**更新日期**: 2026-11-23
**English**: [07-distributed-state-and-consistency.md](07-distributed-state-and-consistency.md)

## 1. Demo 与生产的鸿沟

单 Worker 原型会掩盖竞态。一旦多个 API Pod、并行子 Agent 或滚动发布开始共享任务状态，缺 fencing token、跨 `await` 的数据库锁，以及双写竞态，就会静默改坏线上记录。

## 2. 真实生产翻车现场

- **DEF-07-01 · 并行工具调用下的事件循环死锁**：升级到会一次发出 3–5 个并发工具调用的更强模型后，潜伏死锁暴露出来：并行子 Agent 在同一次事件循环上，把同步的 `SELECT ... FOR UPDATE` 行锁一直持有到远程 `await` 返回。
- **DEF-07-02 · 僵尸 Worker 脑裂**：慢 Worker 在 GC / 网络暂停后醒来，覆盖已经接管的更新一次尝试的状态。
- **DEF-07-03 · 游标过早前移导致事件静默丢失**：轮询循环在*解析成功*时前移去重游标，而不是在*下游提交成功*时前移，瞬时错误会静默丢掉事件。
- **DEF-07-04 · 运行时变更 schema**：启动时调用 ORM `create_all()` 会在副本之间竞态，并与带版本的 migration 静默漂移。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-07-01` | `DEF-07-02` | `CHK-07-02` | `L2` | `single-system` | `durable` | — |
| `PAT-07-02` | `DEF-07-02` | `CHK-07-01` | `L2` | `single-system` | `durable` | — |
| `PAT-07-03` | — | `CHK-07-05` | `L2` | `single-system` | `durable` | — |
| `PAT-07-04` | — | `CHK-07-06` | `L2` | `single-system` | `durable` | — |
| `PAT-07-05` | `DEF-07-04` | `CHK-07-01` `CHK-07-04` | `L2` | `single-system` | `durable` | — |
| `PAT-07-06` | `DEF-07-03` | `CHK-07-07` | `L2` | `single-system` | `durable` | — |
| `PAT-07-07` | `DEF-07-01` | `CHK-07-03` | `L2` | `single-system` | `durable` | — |

- **PAT-07-01 · Lease + Heartbeat + 单调 Fencing Token（`generation`）**：
  - Worker 获取有时限的租约（`lease_expires_at`，以及递增的 `generation`）。每一次状态写入都校验 `WHERE task_id = :id AND generation = :expected_gen`——过期僵尸失败关闭（`0 rows updated`）。
  - 通过租约到期加心跳丢失来回收过期运行，并以状态存储的时钟为准。按 `now - started_at` 判断年龄的清理器只能作为兜底，用于没有活跃租约的记录。租约、心跳与各上限之间的关系见[时间与预算总账](../docs/time-and-budget-ledger.zh.md)的 R3。
- **PAT-07-02 · 每个领域对象只有一个执行所有者**：每个 Case / Task 至多一个活动执行所有者（对活动执行施加唯一性约束），并用显式锁串行化同一会话的沙箱操作。
- **PAT-07-03 · 本地事务 + Outbox / 幂等 Inbox，替代 2PC**：不要依赖跨服务、broker 和供应商 API 的分布式两阶段提交——它们大多无法参与，协调者一旦卡住，所有参与者都会被阻塞。业务状态和 outbox 事件写在同一个本地数据库事务里；异步发布，消费者按 `event_id` 去重，保持幂等。代价是下游消费者拿到的是最终一致，而不是即时一致。
- **PAT-07-04 · 热存储与冷存储分离**：操作热状态留在事务数据库、缓存和事件流里；大产物放到对象存储，重型回放 / 分析放到分析存储——禁止在事务请求路径上查询分析湖。
- **PAT-07-05 · 单一 schema 权威**：持久 schema 只通过带版本的 migration 演进，并用真实生产数据库引擎测试（生产引擎的锁行为在嵌入式测试数据库上复现不出来）。
- **PAT-07-06 · 游标只在副作用成功之后前移**：投递保持可重试的 at-least-once，避免静默丢事件。
- **PAT-07-07 · 锁和事务不得跨越远程调用**：在等待远程 HTTP、LLM 或工具调用之前，提交或回滚每一个数据库事务，并释放每一把行锁。

## 4. 上线自检清单

- [ ] **CHK-07-01** 并发与行锁测试跑在生产数据库引擎上（不是嵌入式替代品）。
- [ ] **CHK-07-02** 每一次 Worker 状态更新都检查单调 fencing token / `generation`。
- [ ] **CHK-07-03** 没有任何数据库事务或行锁跨越远程 HTTP / LLM 的 `await` 保持打开。
- [ ] **CHK-07-04** 启动时核验 schema 迁移版本，并禁止运行时自动建表。
- [ ] **CHK-07-05** 在状态提交和事件发布之间崩溃不会丢事件；同一事件重复投递，消费者状态只变化一次。
- [ ] **CHK-07-06** 请求路径上的代码一旦查询分析存储，架构测试就让构建失败。
- [ ] **CHK-07-07** 测试让某个轮询到的事件的下游写入失败，并证明游标没有前移，该事件会被再次投递。

## 5. 诚实边界（`does_not_prove`）

Fencing token 和 Outbox 保证的是内部状态一致性。外部供应商副作用仍然需要幂等对账（支柱 06）。
