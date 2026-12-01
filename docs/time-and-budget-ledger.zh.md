# 时间与预算总账

**状态**: 支柱 03、05、06、07、11 的横切参考
**更新日期**: 2026-11-22
**English**: [time-and-budget-ledger.md](time-and-budget-ledger.md)

支柱 03、05、06、07、11 各自定义了时间上限和预算。这些值互相作用：一个系统可以满足每篇支柱各自的规则，却仍然把正在运行的任务重新投递出去、在外部副作用做到一半时杀掉 Worker，或者把预算花超。这份总账把所有这类值放到一处，并说明它们之间该怎么比较。

---

## 1. 比较之前，先给每个值分类

| 类别 | 含义 | 例子 |
|---|---|---|
| **单次调用** | 只管一次调用；每次重试都重新计时 | `llm_call_timeout`、`tool_call_timeout` |
| **单次尝试** | 管一个 Worker 对任务的一次尝试 | `task_soft_limit`、`task_hard_limit`、`lease_ttl` |
| **共享** | 一个截止时间，被嵌套在里面的所有东西共同消耗 | `sub_agent_budget`、父级墙钟预算 |
| **累计** | 跨调用、重试、尝试和子任务累加 | 回合数、工具调用数、token、每个 Case 的 `$` |

拿单次调用的值去和共享或累计的值比较，却不乘上调用次数，是最常见的总账错误。`budget > timeout` 这样的链可以成立，而预算已经被超出很多倍。

---

## 2. 角色

下面的名字是角色，不是某个库的配置项。请把每个角色对应到你的技术栈里实现它的那个配置项。

| 角色 | 类别 | 由谁设置 | 支柱 |
|---|---|---|---|
| `llm_call_timeout`、`tool_call_timeout` | 单次调用 | 模型客户端、工具 Harness | 01、06、09 |
| `max_retries`、`total_backoff` | 作用在单次调用值上的乘数 | 每一个会重试的层 | 06 |
| `uninterruptible_step` | 单次尝试 | Worker（两个检查点之间最长的一段） | 05 |
| `sub_agent_budget` | 共享 | 编排器 | 04、06 |
| `task_soft_limit`、`task_hard_limit` | 单次尝试 | Worker 运行时 | 06 |
| `termination_grace`、`pre_stop` | 单次进程退出 | 部署平台 | 03 |
| `heartbeat_interval`、`lease_ttl` | 单次尝试，可续期 | Worker 与状态存储 | 07 |
| `stale_cleanup_threshold` | 单次尝试（按年龄判断的清理器） | 控制面 | 06、07 |
| `redelivery_deadline` | 单次投递（即 broker 的可见性超时） | 队列 broker | 06 |
| `case_budget` | 累计 | 预算账本 | 11 |

---

## 3. 规则

### R1 — 一个作用域必须盖住它里面所有东西的总和

对一个按顺序执行多次调用的作用域：

```text
scope_budget >= sum( call_timeout * (max_retries + 1) + total_backoff ) + overhead
```

这条界用来校验配置。运行时要把作用域当成绝对截止时间来执行：每次嵌套调用拿到的是 `min(own_timeout, deadline - now)`，剩余时间不够做出有用结果时就不再发起调用。并行执行的调用共享墙钟时间，所以这条界取最慢的那一支；它们的累计费用仍然要相加（R5）。

算例：`llm_call_timeout = 300s`，`max_retries = 2`，`tool_call_timeout = 120s`，最多 8 个回合。

```text
8 * (300 * (2 + 1) + 120) = 8 * 1020 = 8160s
```

1800 秒的 `sub_agent_budget` 比上面任何一个单独的超时都大，但最坏情况约是这个预算的 4.5 倍，除非它被当成截止时间来执行。

### R2 — 兄弟之间不排序

同一个回合里的一次 LLM 调用和一次工具调用是兄弟关系，谁都不必比谁长：五秒的查表工具和十分钟的推理调用都是合理的。它们各自只和父作用域比较，不互相比较。

### R3 — 单次尝试链

```text
redelivery_deadline > stale_cleanup_threshold > task_hard_limit > task_soft_limit
task_hard_limit - task_soft_limit >= cleanup_reserve
task_soft_limit > every shared budget nested in one attempt
lease_ttl >= k * heartbeat_interval      (k = 3 is a common starting point)
```

- `redelivery_deadline > task_hard_limit`：否则 broker 会把还在运行的任务交给第二个 Worker。
- `cleanup_reserve`：软上限信号必须留出足够时间，赶在硬杀之前把状态刷出去。
- 租约到期是回收一次尝试的首要信号，并且以状态存储的时钟为准（支柱 07）。`stale_cleanup_threshold` 是按年龄判断的兜底手段，用于没有活跃租约的记录。因为它量的是年龄，所以必须大于 `task_hard_limit`；它又要赶在 broker 重新投递之前，这样重新投递的消息看到的是已释放的记录，而不是仍标记为运行中的记录。
- `lease_ttl >= k * heartbeat_interval` 能容忍 `k - 1` 次心跳丢失。

### R4 — 退出等的是一个步骤，不是一个任务

```text
termination_grace >= pre_stop + uninterruptible_step + margin
```

不要按最长任务来定宽限期。跑几十分钟到数小时的运行，滚动发布、节点排空和可抢占资源都等不了。比宽限期更长的任务必须做检查点（支柱 05），并由带 fencing 的继任者续跑（支柱 07）；进程被杀时还在途中的外部副作用，变成 `RESULT_UNKNOWN`（支柱 06）。反过来读，这条不等式就是步骤长度的上界：`uninterruptible_step <= termination_grace - pre_stop - margin`。

### R5 — 重试相乘，累计预算相加

客户端库的重试、应用层的重试和队列的重新投递是相乘的：三层各试三次，最多是 27 次调用。每一类失败只让一层持有重试预算，或者显式给乘积设上界，并把它算进 R1。

回合数、工具调用数、token 和花费在并行子任务之间是相加的。单个 Worker 的上限不是任务级上限；要对同一套共享预算账本做预留（支柱 11）。

---

## 4. 核验清单

- [ ] 有一个契约测试读取已部署的配置，并断言 R1、R3 和 R4，其中包含重试乘数。
- [ ] 测试读不到的值报告为 `UNKNOWN` 并使测试失败；不得当作已满足。
- [ ] 每个作用域预算在运行时都按绝对截止时间执行，并有测试证明嵌套调用拿到的是剩余时间，而不是它自己的完整超时。
- [ ] 退出测试向一个任务时长超过 `termination_grace` 的 Worker 发送终止信号，并证明任务做了检查点，且在新的尝试下续跑。

---

## 5. 诚实边界（`does_not_prove`）

总账约束的是时间和次数。它不会让外部副作用变得可以安全重复（支柱 06），也证明不了某个预算对负载来说大小合适——它只证明配置的各个值之间不会互相矛盾。
