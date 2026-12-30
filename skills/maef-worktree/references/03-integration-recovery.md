# 集成、恢复与保留

## Agent 交付与集成

Agent 交付时报告：Worktree 用途/路径、分支、共同基线 SHA、Commit SHA、写集、工作区/推送状态、测试命令与精确证据，以及未完成事项。没有提交的改动也须明确报告，不把 `DONE` 或 PR 已创建当成集成。

默认 Cherry-pick 到 Task Integration 工作区；仅在项目既有策略或明确集成设计要求时 Merge。集成前：

- 核验目标分支与基线、实际提交、重复提交、PR/远程同步状态及工作区干净程度。
- 确认 cherry-pick 不会遗漏依赖提交或重复已集成内容；保留原分支/提交引用，直到集成结果可验证。
- 冲突时分别查看两侧 diff 和来源，不选边覆盖。未能无损整合时停止冲突文件并报告。
- 集成后运行受影响测试和项目强制门禁，记录最终集成 SHA。旧 SHA 的测试不能自动作为新实现的证据。

Git 本地提交不是远端持久化；推送须符合项目授权。无远程访问时报告 `UNKNOWN`，不声称已同步。

## Session 接续

先检查原路径和仓库身份，再核对 `git worktree list --porcelain`、分支、HEAD、`git status --short --branch`、未跟踪文件、ahead/behind、未推送提交、PR/集成状态及项目任务记录。比较现场与最近交接的 SHA/写集；不一致则查明原因，保留现状。原 Worktree 存在时复用，缺失时先从 Git/远端和 Artifact 查找成果；证据不足时标 `UNKNOWN`，不得盲目重建同名路径或分支。

写回项目已有恢复入口的最小信息：Worktree 用途、实际路径、分支、基线/HEAD、dirty/untracked/未推送摘要、当前写入者、集成状态和下一步。无恢复需要时不额外生成报告。

## 清理

默认保留 Worktree。只有明确需要清理且动作获授权时，才逐项核验：

- 无 staged/unstaged/untracked 重要资产；无未推送或未集成提交。
- 无 Agent/Session 正在使用；无未完成 PR、后续依赖或恢复材料。
- 目标分支和提交能从目标主线、其他引用或正式 Artifact 找回；不只依据 PR 状态判断。

任一项未知即不清理并报告。清理不得隐含删除分支/提交；分别核实和处理。不得用 `git worktree remove --force`、`git clean` 或 `git branch -D` 绕过保护。

## 典型用法

### 单 Agent 简单修复

当前工作区身份、授权和状态正常且目标分支正确时，直接复用。完成后提交/验证按项目 Git 规则执行，不新建多余 Worktree。

### Integration + 两个 Agent 并行

主 Agent 标记 Integration Worktree 和基线；确认写集互不重叠后，为 Agent A、B 分别分配 Worktree/分支。各自提交并报告 SHA 和证据；主 Agent 在 Integration Worktree 按依赖顺序 Cherry-pick、处理冲突并回归验证。共享索引/状态文件只由主 Agent 更新。

### Session 中断

恢复时先找到原 Worktree 和分支，核对 HEAD 与工作区；根据真实提交和测试证据继续。Session 更换不触发新 Worktree。

### Desktop 权限不足

Git 创建目标路径时报拒绝时停止，不换到更宽目录或借子 Agent 试写。请求用户通过 Codex 支持界面授权，收到授权后重查目标路径，再决定是否可继续。
