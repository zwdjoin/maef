# Codex Cloud Worktree 边界

- Worktree 必须位于当前 Cloud Task 实际可访问的工作空间中；路径可写性须实际核实。
- 同一个 Cloud Task 的工作目录里可按需建立多个 Worktree，但同一 Worktree 同时只由一个 Agent 写入。
- 不同 Cloud Task 的文件系统默认隔离。不要假设本地未提交文件、`/workspace` 路径、缓存或 Worktree 跨 Task 共享。
- 同 Task 内 Session 接续：先核验是否仍在原环境和原路径，再检查 Worktree、分支、HEAD、dirty/untracked 和未推送提交。
- 新 Cloud Task 接续：先从远端分支/提交或宿主明确支持且可读的持久化 Artifact 恢复；不能以旧 Task 的本地路径证明成果存在。关键资产无法定位时标 `UNKNOWN`，不得重建覆盖。
- 推送、创建 PR 和访问远端仍受本 Task 的授权、连接、仓库访问和分支规则约束。Worktree Skill 不提供额外网络权限或跨 Task 协调。
- Cloud Environment 的工具链、网络和 Task 持久化诊断由 `develop-cloud-environment` Skill 负责；本页只规定 Worktree 的使用边界。

## Cloud Task 记录示例

在项目已有 Task/HANDOVER/Progress 位置追加最小映射（仅在恢复或并行确有需要时）：

```text
Integration: <path>, <branch>, base <sha>, HEAD <sha>
Agent A: <path>, <branch>, base <sha>, HEAD <sha>, write set <paths>
Persistence: pushed <yes/no/unknown>; PR <URL/none/unknown>
```

优先使用已有记录格式；不要新建全局 Workspace/Session 注册表。
