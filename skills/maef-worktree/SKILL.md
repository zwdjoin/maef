---
name: maef-worktree
description: 按需指导 MAEF 项目内单个研发 Task 的 Codex/Git Worktree 选择、隔离、并行交接、集成和恢复。适用于创建或复用 Worktree、恢复跨 Session 工作、集成 Agent 提交及安全清理；不建设 Worktree 管理器或权限机制。
---

# MAEF Worktree 使用指导

## 能力定位

指导 Agent 使用 Codex 宿主和 Git 已有的 Worktree 能力。Worktree 是 Git 工作目录，不等于 Agent、Task 或 Session；Skill 是操作指导，不提供互斥、授权、沙箱或生命周期强制能力。MAEF 不建设全局 Registry、Lease/Fencing 服务或 Worktree 管理器。

## 启动步骤

1. 读取项目 `AGENTS.md`、当前 Task/授权和 `git status --short --branch`、`git rev-parse HEAD`。
2. 先检查已有 Worktree、分支、未提交/未跟踪/未推送成果和其他 Agent 的占用，再判断复用还是隔离。
3. 简单单人工作沿用当前合适的工作区，不为“每个 Task/Session 一个 Worktree”机械创建；用户明确要求隔离、需要并行写入、现工作区不适合目标分支或实验需要隔离时才新建。
4. 按需加载对应参考：通用创建与隔离读 [00](references/00-selection-workflow.md)；Cloud 读 [01](references/01-cloud-platform.md)；Desktop 权限读 [02](references/02-desktop-permissions.md)；集成、恢复、清理读 [03](references/03-integration-recovery.md)。

## 核心原则

- 优先复用 Codex 原生 Managed Worktree；分清 Task Integration 工作区与 Agent 工作区，不因宿主已创建 Chat Worktree 就假设它是集成工作区。
- 创建前确认仓库、基线、目标路径、分支是否已占用及现有成果。信息冲突或归属不明时停止相关写操作，保留现场并报告。
- 一个 Worktree 同时只安排一个写入者。并行前为每个 Agent 明确互不重叠的写集和集成负责人；只读 Reviewer 不需要写入 Worktree。
- Agent 独立提交并交付基线、Commit SHA、写集和测试证据。默认由集成者在干净的 Integration 工作区 Cherry-pick；冲突先对账，不覆盖双方有效成果。
- Session 结束、Agent 完成、PR 创建或 PR 合并均不自动意味着 Worktree 可删除。清理前核对 dirty/untracked、未推送/未集成提交和恢复材料；默认保留。
- Cloud 与 Desktop 权限及持久化边界不同，分别按 references 核验。宿主行为、互斥或跨 Task 共享无证据时标记 `UNKNOWN`。

## 相关规则

分支/PR/CI 由 Native Skill 的 [Git 与质量门禁](https://github.com/zwdjoin/maef/blob/main/skills/maef-native-development/references/04-git-and-quality.md)维护；进度和证据由 [进度与恢复](https://github.com/zwdjoin/maef/blob/main/skills/maef-native-development/references/05-progress-recovery.md)维护。本 Skill 不建立第二套任务状态或交付记录。
