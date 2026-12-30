---
name: maef-native-development
description: 从产品愿景启动项目，按需建立最小产品知识与研发规则，并使用 Codex 原生多 Agent 协作推进获授权的软件研发；普通开发任务按需加载细则，简单 Bug 修复走短路径。
---

# MAEF 原生协作研发

## 规则优先级

冲突按适用范围处理，顺序为：平台安全与工具权限；用户明确授权和任务写入边界；项目规则及现行强制质量门禁；本 Skill 通用 MUST；本次专项规则；SHOULD 建议与经验。较高层只约束其范围，不会自动授权低层扩大写入。专项规则可补充通用流程，但不能放宽授权、安全或项目门禁。冲突和权威来源不明时指出冲突，仅暂停受影响操作。

## 基本边界

MAEF 提供通用研发方法。项目维护业务、需求、任务、授权、质量与验收，专属数据不进入框架。Skill 不授予权限，冲突时遵循更高优先级约束并说明。

## 启动与规则来源

读取项目 `AGENTS.md` 和当前任务，执行 `git status --short --branch`、`git rev-parse HEAD`。按下表只读相关规则和实现。宿主支持时显式激活，不支持或状态不可观测时读权威副本并记 `UNSUPPORTED` 或 `UNKNOWN`。不得把读取规则说成已激活或已加载。缺强制规则只阻断依赖项，见[激活契约](references/01-skill-activation.md)与[来源](references/00-rule-sources.md)。

## 按任务加载

| 任务 | 入口 |
| --- | --- |
| 普通 Bug 修复 | [短路径](references/06-task-routing.md#普通-bug-修复短路径)，任何可能写入前必须读[统一 Git 生命周期规则](references/04-git-and-quality.md#git-工作区分支提交与-pr-生命周期) |
| 新项目或接管 | [启动](references/10-project-bootstrap.md)，需要示例才查[任务提示词](references/16-task-prompts.md) |
| 新建文件或调整代码/目录归属 | [项目组织](references/02-project-organization.md) |
| 文档创建、编辑、合并、拆分、归档或知识库整理 | [文档治理](references/17-document-governance.md)，涉及路径调整再读[项目组织](references/02-project-organization.md) |
| 需求、授权或功能 | [需求](references/03-product-requirements.md)，开发加读[开发前约定](references/07-development-startup.md)和测试门禁。MAEF 自身审批另查 `.agents/policies/00-approval-boundaries.md` |
| 架构、复杂或高风险设计、公共接口与数据模型 | [技术设计](references/09-design-principles.md)及相关契约、ADR |
| 任何 Git 写入、Worktree/Branch、Commit/Push、PR、Review、CI 或集成 | [统一 Git 生命周期与质量门禁](references/04-git-and-quality.md)，正式验收查需求，证据适用性查恢复 |
| 跨会话恢复 | [进度与恢复](references/05-progress-recovery.md)，先看当前摘要 |
| 委派或独立评审 | [Agent 合同](references/08-agent-contract.md)，委派加读[模型选择](references/11-model-selection.md)及适用角色 |
| 复盘、维护或打包 | 分别查[经验](references/14-project-learning.md)、[维护](references/15-framework-maintenance.md)、[工具](references/12-maef-tools.md) |
| 用户汇报 | [沟通](references/13-user-communication.md) |

项目文件分类、历史边界和保留要求由项目维护。修改文档时查阅[文档治理](references/17-document-governance.md)。

## 不可省略的底线

- 保护已有改动，按授权写入。先查同用途文件，局部更新，保留来源与历史。简单任务单 Agent。
- 任何可能产生 Git 写入前，必须识别任务是否延续既有研发批次，并检查复用 Worktree、Branch 和 PR；新提示词、新 Session 或任务编号变化不得自动触发新资源。详细操作只以 `references/04-git-and-quality.md` 为准。
- 区分需求确认、实施授权、实现、集成和正式验收。执行相关测试与强制门禁，保留失败，未知如实标明。
- 成果回写原权威记录，PR 与 CI 查实时状态。`ready_to_resume` 仅作诊断，逐项核对任务资格，继续无依赖的授权工作，不虚构任务。
