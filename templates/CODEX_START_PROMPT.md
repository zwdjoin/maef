# Codex 首次接管 MAEF 的提示词

请将当前 Git 目录作为 MAEF Core 项目接管，先执行 `git status --short --branch`、`git log -3 --oneline`、`python -m unittest discover -s tests -v`，读取 README.md、AGENTS.md、docs/architecture/ARCHITECTURE.md、docs/contracts/CONTRACTS.md、docs/roadmap/RELEASE_PLAN.md 与 UIM 对接清单。

目标：持续完善 MAEF，遵守框架/项目数据分离、可审计的状态/审批、知识捕获、真实验收、最小化 Token。不要删除历史、覆盖已有实现或假设已连接 UIM；不得将普通聊天记录视为批准基线。对于简单任务使用 Codex 原生单 Agent；复杂任务才调用原生子 Agent 并记录分工。优先把 UIM 最新真实缺陷变成可复现契约测试，再修改 MAEF；每轮产出代码、测试、Git commit 与 UIM 兼容性说明。完成实际测试前不得宣称成功。

首次任务：盘点 v0.1.0 的风险与缺口，尤其是 Git+SQLite 崩溃一致性、审批鉴权、任务租约恢复、UIM 旧 adapter 映射、Codex 权限/Runner 真实兼容性。先整理风险与测试计划，再按优先级逐项开发。
