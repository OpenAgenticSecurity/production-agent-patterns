# 采用、符合性验证与 Assurance 边界

**状态：** 采用指导，不是经过验证的 Runtime 认证。**English:** [adoption-and-assurance.md](adoption-and-assurance.md)。

## 1. Runtime 团队的三步路径

1. **选择真实的故障边界。** 从[工单写入示例](quickstart.zh.md)开始，或在[目录](catalog.zh.md)中寻找 Defect。明确涉及的用户、租户、工具和外部副作用。
2. **落实加固方式。** 从 `DEF` 关联到 `PAT`，再通过 [Bindings](../bindings/README.md) 映射到实际技术栈。记录前置条件和反例。
3. **在自己的系统中验证。** 对测试环境执行对应 `CHK`，保留真实外部副作用、负向测试、故障后对账及证据限制。仓库示例或静态配置 Probe 并非生产 Runtime 符合性测试。

例如针对成功提交后响应丢失（`DEF-06-04`），应使用固定幂等键运行同一操作；丢弃成功响应；保持 `RESULT_UNKNOWN`；独立查询外部系统；拒绝使用同一幂等键的不同 Payload。本地内存示例只说明概念，并未证明远端系统行为。

## 2. 什么样的 Conformance 检查才有价值

使用者的每一项检查都应记录：

| 字段 | 预期证据 |
|---|---|
| Target | 产品、版本、Commit、Runtime 配置和环境 |
| Risk | DEF/PAT/CHK 编号、租户/Actor、副作用类型和授权 |
| Preconditions | 工具能力及假设，例如目标支持幂等或 Fencing |
| Stimulus | 精确请求、注入故障和重试序列 |
| Oracle | 独立读回或可验证状态转换 |
| Result | `PASS`、`FAIL`、`UNKNOWN` 或 `NOT_RUN` |
| Limitations | 未验证性质及 `does_not_prove` |

引用 ID 不代表测试已经可执行；静态 Probe 通过只证明其输入条件。一次测试不能证明一般意义上不存在重复写入、越权副作用或数据外泄。

## 3. 验证类型及边界

| 类型 | 擅长解决 | 不能证明 |
|---|---|---|
| Static / 配置声明 Probe | 超时、连接池、压缩阈值的不等式 | 生产环境真实配置一致 |
| Integration / 状态读回 | 端到端 Tool Effect 和授权 | 所有并发与故障情形 |
| Fault Injection / 并发 | 提交后超时、旧 Worker、重启 | 未探索的并发交错 |
| Adversarial / Policy | 跨租户、间接注入、委托越权 | 对全部攻击与模型都安全 |
| 生产环境独立观测 | 漂移、预算、恢复 | 观测范围以外的正确性 |

应优先利用已有工具，无需为采用本目录而安装一个庞大 Runtime 依赖。

## 4. 与交付、产品体验的关系

- [agentic-sdlc](https://github.com/OpenAgenticSecurity/agentic-sdlc) 治理 Agent 产生的代码如何测试、审查及合并，并不直接保证运行中的 Agent 工具安全。
- Agent UI 可以使用独立的产品体验/设计流程验证视觉与交互品质；这与 Runtime 副作用、隐私和策略保证不同。
- 本仓库的 `RUNTIME-L1/L2/L3` 与交付仓库的 `SDLC-L0/L1/L2` 不是同一个成熟度轴，应分开报告。

## 5. 什么是可用的 Agentic System Assurance

未来可执行的 Assurance 需要机器可读的 **Intent**、**Identity/Grant**、**Execution/Effect**、**Evidence** 和 **Decision** 契约。控制平面负责决策、执行边界负责强制、独立证据负责验证实际副作用；裁判不能只依靠 Agent 的自述。

当前 Catalog 属于知识追踪体系；三个 Probe 仅验证声明输入。本仓库尚未提供受信远程观察者、完整生产符合性测试套件、Runtime 授权网关，Pattern 也尚未获得独立重复实证。在真实使用者证明之前，不能声称这些能力已经具备。

## 6. 采用成功的判断标准

新团队应当能复现一次故障、选择相关 Pattern、在自己的 Adapter 上执行对应 `CHK`、产生可审查证据，并解释剩余未知项。重点衡量首次真实故障复现时间、按风险加权的验证覆盖和错误放行事件，而不只是 Catalog 的规模。
