# 支柱 10 — 权限、安全与 Secrets（Confused Deputy 防御）

**更新日期**: 2026-11-23
**English**: [10-permissions-security-and-secrets.md](10-permissions-security-and-secrets.md)

## 1. Demo 与生产的鸿沟

如果一个 Agent 架构对间接提示注入的唯一防线是「更好的系统提示」或「第二个 LLM 守卫模型」，它就没有确定性边界：这两种防线都是概率性的，可以被绕过。Agent 持续吞入攻击者控制的邮件、网页、PR、工单和日志。本支柱采用的威胁模型是 **Confused Deputy**：假定 LLM 在任意一轮都可能被劫持，并在模型之外确定性地执行每一道信任边界。

## 2. 真实生产翻车现场

- **DEF-10-01 · 只读工具外泄**：即使所有写工具都关掉，被劫持的 Agent 只要既能读敏感内部数据（日志、密钥、知识库），又能调用出站读工具（`web_fetch`、外部搜索），就可以把数据嵌进 URL 查询或搜索串里带出去。
- **DEF-10-02 · 完全不用出站工具的外泄**（`evidence: public`；公开报道的案例，不来自来源平台）：模型输出一张 Markdown 图片或一个链接，把数据带在 URL 里，用户的客户端会自动去加载；或者通过一个被允许的写工具（工单评论、邮件、提交）把数据写到外部人员读得到的地方。
- **DEF-10-03 · 模型提供的租户 / 目标 IDOR**：信任 LLM 工具参数里的 `tenant_id`、`user_id` 或目标 URL，会让提示注入跨过租户边界，或打到云元数据（`169.254.169.254`）。
- **DEF-10-04 · 安全守卫是死的（数据活性缺陷）**：上线一个花费 / 速率守卫去检查 `execution.total_tokens`，但没有任何生产路径填充这一列，守卫就会永远通过 `0 < limit`。
- **DEF-10-05 · Prompt 框定被绕过与 ReDoS**：幼稚的 `<untrusted>` 标签会在 Unicode 不可见字符（`Cf`）、NFKC 折叠技巧，以及灾难性回溯的脱敏正则面前失效。

## 3. 规范架构模式与不变量

每一行把一个模式连到它修复的缺陷和核验它的检查项。各列的定义见 [docs/format.zh.md](../docs/format.zh.md)。

| 模式 | 修复的缺陷 | 核验项 | 级别 | 证据 | 耐久性 | 外部对照 |
|---|---|---|---|---|---|---|
| `PAT-10-01` | `DEF-10-03` | `CHK-10-01` `CHK-10-04` | `L1` | `single-system` | `durable` | `AISVS 9.4.1, 9.5.2, 9.5.3, 9.5.4; ASI03` |
| `PAT-10-02` | `DEF-10-01` `DEF-10-02` | `CHK-10-02` | `L2` | `single-system` | `durable` | `AISVS 2.1.2, 9.3.5; ASI01` |
| `PAT-10-03` | — | `CHK-10-01` `CHK-10-03` | `L2` | `single-system` | `durable` | `AISVS 9.2.1, 9.2.8, 9.6.3; ASI10` |
| `PAT-10-04` | `DEF-10-05` | `CHK-10-05` | `L1` | `single-system` | `durable` | — |
| `PAT-10-05` | `DEF-10-04` | `CHK-10-06` | `L2` | `single-system` | `durable` | — |

```text
Untrusted LLM Proposal
  -> Server-Side Identity & Tenant Binding (never trust model args)
  -> SecretRef Resolution Inside Workload Boundary (secret manager / KMS / HSM; zero plaintext in prompt/logs/receipts)
  -> PDP Policy Gate (Fail-Closed · Shadow -> Enforce · Canonical Args Hash Grant)
  -> PEP Execution Boundary (Egress-Isolated · Out-of-Band `safety_epoch` Emergency Stop)
```

- **PAT-10-01 · 服务端绑定身份、衰减委托与不透明 `SecretRef`**：区分可追责的人、Agent 工作负载身份、运行时实例和任务。使用短命、绑定 resource / audience 的凭据，子权限不得超过父权限的当前范围，父级撤销立即传播。禁止把原始 API key、token 或密钥存储路径放进 Prompt、记录、数据库明文或回执。
- **PAT-10-02 · 感知污点的读写与出站分离**：给外部不可信数据打标（剥掉 `Cf` 不可见字符并做 NFKC 归一，这只是 Prompt 卫生，不是唯一安全边界）。会话一旦读过高敏感内部数据，就**关掉或严格按域名允许出站网络 / fetch 工具**，封住只读外泄。另外两条通道也按同一条污点规则当作出站处理：**渲染出来的输出**（剥掉或代理远程图片，不自动加载允许名单之外、由模型给出的 URL），以及**目的地能被外部人员读到的写工具**。
- **PAT-10-03 · 原子的一次性批准与带外遏制**：把高风险批准绑定到 `(actor, task, tool, target, canonical_args_hash, expiry, nonce, policy_version)`，并在所有服务实例上**原子地校验并消费**该批准，使并发重放至多执行一次。翻转带外 `safety_epoch` 必须撤销授权、停掉排队中和正在运行的工作、收紧出站、隔离被投毒的记忆，并在受控恢复之前保全证据。
- **PAT-10-04 · 有界的结构化解析**：把 LLM 的 JSON 输出当作敌意输入——限制 JSON 嵌套深度、总节点数和正则匹配超时；拒绝重复的 JSON 键和外部 `$ref`。
- **PAT-10-05 · 核验守卫的数据活性**：每个安全 / 预算守卫都必须有经过核验的生产写入者，以及一条证明攻击会被拒绝的负向测试。

## 4. 上线自检清单

- [ ] **CHK-10-01** 负向测试证明跨租户 ID、被放宽的子范围、`169.254.169.254` SSRF、被篡改的参数，以及并发批准重放都会以认证、授权或校验失败的形式被拒绝。
- [ ] **CHK-10-02** 高敏感会话不能在读取内部密钥 / 日志的同时，调用不受限的出站 fetch / 搜索工具、写入外部可读的目的地，或让模型给出的远程 URL 被渲染加载。
- [ ] **CHK-10-03** 事件遏制演练证明：即使模型无响应，带外急停仍能停掉排队任务，且恢复不能重新加载已隔离的记忆。
- [ ] **CHK-10-04** 密钥扫描加上运行时 env / `/proc` 检查，证明零明文泄漏。
- [ ] **CHK-10-05** 模糊测试向模型输出解析器喂入深度嵌套的 JSON、超大文档、重复键、外部 `$ref`，以及正则最坏情况；每一种都在限定时间内被拒绝。
- [ ] **CHK-10-06** 对每一个安全或预算守卫，都有测试经由生产代码路径写入数据，并证明守卫读到的不是默认值；另有负向测试证明守卫会拒绝一次攻击。

## 5. 诚实边界（`does_not_prove`）

确定性边界收口的是爆炸半径和外泄通道。它们消除不了在被允许的只读范围内发生的语义推理错误。允许名单内的目的地和隐蔽通道（会记录查询的受允许域名、DNS、时序）仍然是残余的外泄路径。
