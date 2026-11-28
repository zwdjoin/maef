# MAEF Codex Native 中文版变更记录

## v2.1（2026-11-16）

本版在 v2.0 基础上增加三项**按需启用**的能力，不恢复 Python Agent 编排器。

1. **Git worktree 并行隔离**：`references/worktree.md`；包含使用条件、文件所有权、真实工作目录和沙盒权限核验、分支基线、集成后的二次验证及安全清理规则。
2. **需求变更与轻量日志**：`references/change-and-log.md`；新增 `CHANGE.md` 和 `WORKLOG.md` 模板，提供需求/验收变更影响分析、版本追踪、角色单点写入和跨会话恢复。
3. **质量门禁与 AI Coding 度量**：`references/quality-gates-and-metrics.md`；新增 `REVIEW.md`、`metrics-tasks.csv`、可选 CI 示例及仅用于事实数据统计的 `scripts/metrics-summary.sh`。

同时更新 `SKILL.md`、`workflow.md`、`delegation.md`、`quality.md`、`persistence.md`、项目 `AGENTS.md`、5 个相关自定义 Agent 指令与状态/任务模板。

**不提供**：自动子 Agent worktree 工作目录切换、自动收集 Codex Token/质量指标、无需配置即可强制阻断的 CI、自动信任模型填写的审批字段、后台 Python 调度或 SQLite 事务引擎。

## v2.0

- 原生 Codex 多 Agent 委派与中文角色模板。
- S/U/D/V/R 五维复杂度评分，Simple / Standard / Strict 动态流程。
- 轻量 Agent 委派契约、AI Coding 防错、按需 `.maef` 恢复。
