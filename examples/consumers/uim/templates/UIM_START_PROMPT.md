# Codex / ChatGPT Work 接管 UIM 的提示词

使用 UIM 现有 Git 项目和分支，不创建新仓库、不自动更改远程配置。首先检查 `git status --short --branch`、`git remote -v`；读取 AGENTS.md、CONTEXT.md、HANDOVER.md、PROJECT_STATUS.md，最新 M0 工程审计/整改以及 SPEC-001 D1–D9 相关确认记录和 SPEC-002 恢复进度。

已确认原则：SPEC-001 D1-D9 仅总体设计方向确认，不等于完整 SPEC 批准；M0 不自动通过。禁止无审核覆盖冻结契约、批准的设计、Codex 的未提交改动。优先继续 UIM-SPEC-002 统一设备与能力模型规范原文恢复。根据现有 `engineering/framework.lock.yaml`、`engineering/maef_adapter.yaml` 和 MAEF Git commit 审查候选集成，先运行只读 `maef project audit` 和干运行 `maef project integrate`。完成 compatibility review 之前不得启用候选任务自动调度。遇到系统级框架问题，使用 `maef feedback capture` 记录证据；对产品问题仍由 UIM 自己决策与修复。
