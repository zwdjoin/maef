---
name: maef
description: 在 Codex CLI 中按任务复杂度组织原生多 Agent 研发协作。适用于用户明确要求 MAEF、复杂功能交付、跨模块重构、长期研发任务或协作流程管理；包含中文交接、按需 worktree 隔离、需求变更与工作日志、质量门禁及指标统计，不强制小任务使用多 Agent。
---

# MAEF：Codex 原生多 Agent 工程协作

以**中文**与用户沟通、输出交接和项目记录。代码标识符、路径、命令及用户要求的语言保留原样。不要把英文 API 名称翻译成无法使用的名称。

## 始终执行的原则

1. 尊重用户目标及仓库现有规范。先做**最小必要探索**，不要为简单任务扫描全仓库。
2. 使用 `references/complexity.md` 的五维评估选择模式：**Simple / Standard / Strict**。不确定时先限量探索再重评；用户指定模式时优先遵循，但高风险操作的授权和验证仍需满足。
3. **Simple**：当前主 Agent 直接修改和验证，不委派子 Agent，不建立过程文档。**Standard / Strict**：主 Agent 以协调为主，按需委派；不机械启动六种角色。
4. 委派必须使用**当前 Codex 提供的原生子 Agent 能力**；禁止为此另起 `codex exec`、Python Agent Runner、Agents SDK 或自建消息服务。没有可用原生委派工具时说明并采用单 Agent 流程，不假装已启动子 Agent。
5. 按 `references/delegation.md` 明确每次委派的目标、范围、边界、交付和验证；默认避免多个写入 Agent 共享文件。并行写入确有收益且存在冲突风险时读取 `references/worktree.md`，先核对实际工作目录与沙盒可写权限。角色与 worktree 都不是权限隔离。
6. 绝不将猜测当事实、将 Agent 自述当测试结果，或为了完成任务而虚报通过。遵守 `references/quality.md`；涉及门禁判定或长期质量改进时读取 `references/quality-gates-and-metrics.md`。只有真实 CI 运行和仓库保护规则可以提供机器强制门禁。
7. Standard 仅在必要时保留简要计划；只有 Strict、跨会话或用户明确要求时按 `references/persistence.md` 使用 `.maef/`。涉及需求范围、验收或接口变更，以及跨会话工作日志时读取 `references/change-and-log.md`。若已有 `.maef`，先读取、比对，绝不清空重建。
8. 模式可在执行中升级/降级；发现范围扩大、隐藏依赖、高风险、反复失败或测试无法覆盖时重新评估，向用户简要交代重要变化。
9. 优先完成获授权、可逆的工作；只有涉及缺失的关键产品决策、实质扩展范围或不可逆高影响操作时才暂停请求决定。

## 按需读取

- **每次分类**：`references/complexity.md`（已经熟悉规则时无需反复全文读取）。
- **计划/执行不同模式**：`references/workflow.md`。
- **调用子 Agent、角色分工或并行**：`references/delegation.md`。
- **并行写代码、Git 隔离与集成**：`references/worktree.md`。
- **修改、测试、代码审查、验收**：`references/quality.md`。
- **Strict/关键变更质量门禁、CI、质量度量**：`references/quality-gates-and-metrics.md`。
- **长任务、跨会话、恢复或 Strict 追踪**：`references/persistence.md`。
- **需求演进、变更影响、里程碑日志**：`references/change-and-log.md`。
- **项目自定义 Agent 初始化**：参照 `assets/project-template/`，仅合并缺失内容，不覆盖既有配置。

## 简要输出契约

Simple：`完成内容 / 验证结果 / 未验证项`。

Standard / Strict：先简要说明 `模式（S/U/D/V/R 与总分）/ 主要风险 / 是否委派`；最终给出 `交付内容 / 实际执行的验证及结果 / 尚存问题 / 下一步（如有）`。不要为输出评分而创建不必要的文件。
