# Companion Split

**中文**: [companions.zh.md](companions.zh.md)

This page says which OpenAgenticSecurity repository to open. It does not add a defect, a pattern, or a check, and it does not raise any evidence grade.

## 1. Which question you have

| You are trying to | Open |
|---|---|
| Stop a coding agent from grading its own homework while it edits a software repository | [agentic-sdlc](https://openagenticsecurity.github.io/agentic-sdlc/) |
| Harden an agent runtime that you build and operate, including its failures, fixes, and checks | This repository |

## 2. What each repository holds

| | agentic-sdlc | production-agent-patterns |
|---|---|---|
| Subject | A repository in which a coding agent writes code | A long-running agent runtime that can affect other systems |
| Unit you reuse | Rules the agent must read, checks it cannot skip, and a merge boundary it cannot approve for itself | One defect (`DEF`), the hardening that addresses it (`PAT`), and the check that shows the hardening holds (`CHK`) |
| Where to read it | [Project site](https://openagenticsecurity.github.io/agentic-sdlc/) and the [repository](https://github.com/OpenAgenticSecurity/agentic-sdlc) | This site. The pillar files are the source |
| What it does not do | It does not specify how a runtime you operate survives restarts, unknown results, or confused-deputy tool use | It does not install rules into a repository, and it does not judge a pull request |

## 3. Honest Limits (`does_not_prove`)

The split names two jobs. It does not make either body of work complete, and it does not review the entries in this repository. Those entries remain candidates observed on one system, as [format.md](format.md) defines. Libraries that frame untrusted output, check an MCP client, own a sandbox, or verify caller identity sit outside this repository. Code in them does not change an evidence grade here.
