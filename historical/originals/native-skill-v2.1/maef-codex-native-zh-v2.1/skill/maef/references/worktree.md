# Git worktree 按需隔离与集成契约

> 仅在**多个实现 Agent 需要同时写代码**、且任务可独立分支交付时启用。独立 worktree 是 Git 的工作目录隔离，不是 Codex 子 Agent 的自动沙盒或权限隔离。主 Agent 负责规划、权限核对、集成和清理；子 Agent 负责约定范围内的改动。

## 0. 先决条件（未满足时退化为串行写入）

- 确认处于 Git 仓库：`git rev-parse --show-toplevel`、`git status --short`、`git branch --show-current`、`git worktree list --porcelain`。
- 核对当前未提交变更是否属于用户或别的任务。**禁止自动丢弃、stash、reset、clean、强制切换或覆盖**已有内容。
- 任务之间修改范围尽量不重叠、接口边界明确、可以分别验证。工作树基于明确的基线提交；检查双方依赖和分支关系。
- 核对 Codex 沙盒的实际可写路径。如果 worktree 在仓库外而无访问权限，**先使用已有授权的路径，或退回串行**；提示词不会改变工具权限。
- 当前 Codex 原生委派必须能够把工作目录/分支要求明确传递给子 Agent。**创建 worktree 本身不保证子 Agent 自动在其中执行**。每个子 Agent 开始前需核对 `pwd`、`git rev-parse --show-toplevel` 和分支。

## 1. 启用条件和隔离方式

| 情况 | 策略 |
| --- | --- |
| 只读 Explorer/Reviewer 并行 | 无需 worktree；评审在稳定提交/差异上进行 |
| 只有一个实现 Agent | 默认在当前工作树串行 |
| 两个 Agent 修改不同文件 | 可以明确文件所有权；仍需核对共享状态/生成物 |
| 并行开发涉及跨文件依赖或潜在冲突 | 优先独立 worktree + 独立分支 |
| 多 Agent 必须修改同一文件/公共构建产物 | 默认串行；必要时拆成接口先行、后续顺序集成 |

## 2. 并行委派前的书面契约

使用委派消息即可；跨会话 Strict 模式把关键内容记录在 `.maef/STATUS.md` 或任务文件。

```text
任务ID：TASK-xxxx
基线提交：<hash>
分支：maef/TASK-xxxx/<角色或模块>
工作树绝对路径：<已确认的可访问路径>
文件所有权：<允许修改的文件/目录>
禁止写入：<公共配置、别人的任务文件、.maef/STATUS.md 等>
接口契约：<函数/数据结构/行为的约定>
验证要求：<要运行的真实命令与可观测结果>
交付要求：<提交 hash 或差异；可能的冲突和验证证据>
```

同一个 `.maef/STATUS.md` 默认由 Coordinator 在**主工作树单点写入**；其他 Agent 只回传结论，不能并发修改。

## 3. Git 操作示例（在仓库根目录，根据项目实际路径调整）

> 以下命令是**示例而非自动执行脚本**。请先检查状态和授权，确认路径不会覆盖已有文件。分支名和路径由实际任务确定。

```bash
git status --short
git worktree list --porcelain
BASE=$(git rev-parse HEAD)
# 在可写且尚不存在的位置创建隔离工作树
git worktree add -b maef/TASK-001/api ../maef-wt-TASK-001-api "$BASE"
git worktree add -b maef/TASK-001/test ../maef-wt-TASK-001-test "$BASE"
```

子 Agent 在**每条命令前/初始会话**确认真实工作路径，而不是假定 `cwd` 已变化：

```bash
cd ../maef-wt-TASK-001-api
pwd
git rev-parse --show-toplevel
git branch --show-current
git status --short
```

无跨目录写入权限、工作树不存在或基线不一致时，必须停止该并行线并回报，不在主工作树偷偷替代执行。

## 4. 集成与冲突处理

1. 等待相关实现 Agent 完成；记录其分支/提交、所修改文件、实际测试结果。无提交时不得假设有可 cherry-pick 的提交。
2. 主 Agent 检查 `git diff --stat`、`git log`、`git status`，核对范围是否冲突、是否涉及对外接口或生成物。
3. **只有主工作树处于明确、可恢复的状态**，才采用项目认可的 merge / cherry-pick / 经审核的 patch 应用方式；先审查变更，不自动执行有损的 `reset --hard`、`clean -fd`、强制推送。
4. 冲突归 Coordinator 管理，交给明确的实现 Agent 解决，复核冲突处接口与行为；禁止“选 ours/theirs 全部覆盖”作为默认策略。
5. **合并后在集成工作树重新执行适当验证**：子 Agent 在隔离分支通过的测试，不等于集成结果已通过。
6. 清理只在确认分支/提交已保存、无未提交成果且用户或项目策略允许时进行：`git worktree remove <路径>`；分支删除也需额外核对。未确认时保留工作树。

## 5. 失败和回退

- 如果隔离不足、冲突扩大、外部路径不可写或工作树间共享缓存/服务：**降为串行写入**。
- 因系统生成物、数据库、设备状态、端口、测试服务互相影响造成的并发冲突，不属于 Git 能单独解决的范围。
- 状态与报告应写明：并行与否、分支/基线、是否完成集成验证、未解决冲突或清理待办。
