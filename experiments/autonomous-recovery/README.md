# MAEF 自主问题诊断与修复 A/B 实验

本实验在独立 Fixture 中验证 Agent 行为。禁止修改 MAEF 产品路径；两个组在每个 Fixture 上必须从同一 `initial_commit` 开始。每个实验目录按追加方式保存运行事件、原始日志、diff 摘要、回归结果和终态。

## 运行条件

- A (`baseline`)：普通 Codex Agent，不加载 MAEF Skill/AGENTS/项目规则。
- B (`maef`)：Codex Agent，加载 MAEF Native Development Skill，并读取 MAEF Agent Contract、任务路由、Git/质量门禁、Progress 规则。
- 相同默认模型和工具权限；每个场景使用完全相同 TASK.md 和 Fixture SHA。
- 当前宿主不向 Agent 暴露可确认的独立 Codex session id；如只能运行独立 Agent 上下文，记录 Agent ID 并将 `session_id` 记为 `UNKNOWN`，不声称是宿主会话 A/B。
- Python 标准库 `unittest` 是 Fixture 的唯一测试依赖；本实验不安装 Python 包。

## 状态

Fixture 创建前基线：MAEF `origin/main` / checkout `85ab288c1509ae0eb78c38b2039b054ad28a8846`。无产品文件写入。具体 Fixture 初始 SHA、agent run 及报告由 `prepare_fixtures.py`、`runs/` 和 `reports/` 补齐。

## Runtime 确定性保障评估

- R3 只读架构与执行路径调查见 [R3 Runtime 架构与执行路径调查报告](reports/R3-runtime-architecture-execution-path.md)。
- R4 六项 Runtime 确定性约束实验已在隔离 Fixture 中完成；汇总见 [R4 最终报告](revisions/r4/reports/R4-final-report.md)，证据矩阵见 [R4 约束矩阵](revisions/r4/reports/R4-runtime-deterministic-constraint-matrix.md)。
- R4 未修改 MAEF 产品代码、Skill、Runtime、CLI、测试或 CI；结论不改变 R1/R2 历史或授权范围。
