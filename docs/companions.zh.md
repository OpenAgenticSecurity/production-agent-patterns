# 分工

[English](companions.md) | **中文**

这一页说明该打开 OpenAgenticSecurity 的哪一个仓库。它不新增缺陷、模式或核验项，也不提高任何证据等级。

## 1. 你要解决的是哪一个问题

| 你要做的事 | 打开 |
|---|---|
| 不让编码代理在改一个软件仓库时给自己的作业打分 | [agentic-sdlc](https://openagenticsecurity.github.io/agentic-sdlc/) |
| 加固你自己搭建并运维的 Agent 运行时，包括它怎么坏、怎么补、怎么核验 | 本仓库 |

## 2. 每个仓库里放什么

| | agentic-sdlc | production-agent-patterns |
|---|---|---|
| 对象 | 有编码代理在里面写代码的仓库 | 长时运行、能影响其他系统的 Agent 运行时 |
| 可以拿走的单位 | 代理必须读的规则、它跳不过的检查，以及它不能自己批准的合并边界 | 一条缺陷（`DEF`）、应对它的加固（`PAT`），以及证明加固成立的核验（`CHK`） |
| 到哪里读 | [项目站点](https://openagenticsecurity.github.io/agentic-sdlc/) 和 [仓库](https://github.com/OpenAgenticSecurity/agentic-sdlc) | 本站点。支柱文件是源头 |
| 它不做什么 | 它不规定你运维的运行时如何熬过重启、未知结果或 Confused Deputy 式的工具使用 | 它不把规则装进一个仓库，也不评审拉取请求 |

## 3. 诚实边界（`does_not_prove`）

这页分工点出两件不同的事。它不使任何一边变得完整，也不评审本仓库的条目。这些条目仍是一个系统上观察到的候选，定义见 [format.zh.md](format.zh.md)。不可信输出封装、MCP 客户端检查、沙箱底座和调用方身份核验在本仓库之外。那里的代码不改变这里的证据等级。
