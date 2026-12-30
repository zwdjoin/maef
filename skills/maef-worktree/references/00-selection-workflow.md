# Worktree 选择与创建

## 概念与职责

- **Task**：一项获授权的研发工作，可跨多个 Session。
- **Agent**：执行 Task 或其子工作的人/模型角色。
- **Session**：一次宿主执行上下文；结束不代表 Task 完成或 Worktree 应回收。
- **Worktree**：一个实际 Git 工作目录和检出状态。一个 Task 可复用一个集成工作区，并按需要使用 Agent Worktree；Agent/Session 与 Worktree 不永久一一绑定。

主 Agent/集成者明确本 Task 的 Integration 工作区、基线和集成目标。Codex Chat/Managed Worktree 只有经确认用于集成时才是 Integration 工作区。共享索引、状态、HANDOVER 等协调文件由集成者维护。

## 选择

先查 `git rev-parse --show-toplevel`、当前分支和 HEAD、`git status --short --branch`、`git worktree list --porcelain`、目标分支和近期提交。再按当前 Task 的授权、写集和宿主能力决定：

| 情况 | 做法 |
| --- | --- |
| 简单单 Agent 修改，当前工作区匹配目标分支且安全 | 复用当前工作区，不另建 Worktree |
| 用户明确要求独立分支/Worktree | 从指定基线隔离；仍须核验写路径和未提交成果 |
| 两个以上并行写入者可能触及同一仓库 | 每位写入者一个独立 Worktree，提前分配互不重叠写集 |
| 只读调查、Reviewer 或无需文件写入的工作 | 不创建写入 Worktree |
| 需要隔离实验或当前分支不适合本 Task | 新建短期 Worktree，标明用途和基线 |
| 已有对应 Worktree/分支或恢复同一批次 | 优先核验并复用；不因新 Session、任务编号变化或普通修复重复创建 |

“多 Agent”本身不保证并行有收益。写集无法隔离、共享文件负责人不明确或宿主访问能力不清时，改为串行或只读调查。

## 创建前检查与安全

创建前确认：

1. 仓库身份、Task 授权、基线 SHA、目标分支和路径均明确。
2. 当前以及拟用 Worktree 的 staged、tracked dirty、untracked、ignored 重要资产和未推送提交均已识别归属。
3. 目标分支未在其他 Worktree 检出，目标路径不存在或确认为空闲；现有同名 Worktree/分支应复用或报告冲突，禁止覆盖。
4. 新 Worktree 有必要，且所在目录在当前宿主允许读写范围内。

示例 Git 操作（只在授权和检查通过后执行；将尖括号替换为已确认值）：

```sh
git worktree add -b <branch> <path> <base-sha>
git worktree list --porcelain
git -C <path> status --short --branch
git -C <path> rev-parse HEAD
```

不可用 `reset --hard`、`clean -fd`、覆盖路径、强制重命名或删除旧 Worktree 解决冲突。检测到未提交修改时不 stash、搬移或丢弃，除非用户明确授权该具体操作。Git Worktree 目录隔离不提供同一目录的并发写入互斥。

## 写集安排

为每个 Agent 明确目标、精确基线、可改路径、禁止路径、预期提交和测试证据。共享文件只分配一个写入者。Agent 开始写入前再次核对授权、仓库、分支、Worktree、HEAD 和工作区；偏离合同先报告。不要把 Worktree 路径当作权限授权或文件锁。
