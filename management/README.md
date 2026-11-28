# 工程管理与知识入口

本页建立 Git 文档协作约定，不宣称自动化管理器已实现。

| 管理领域 | 入口及记录规则 |
|---|---|
| 远景 | docs/vision/VISION.md：目标、边界与成功依据 |
| 需求 | docs/requirements/README.md：REQ ID、来源、状态、验收与追溯 |
| 架构 | docs/architecture/ARCHITECTURE.md；变更先提案 |
| 研究 | docs/research/README.md；结论必须有来源和限制 |
| 技术验证 | docs/verification/；原始命令与结果在 quality/reports/ |
| ADR | docs/decisions/README.md；候选与批准状态分离 |
| 知识归档 | knowledge/inbox/、knowledge/sessions/；讨论先入 inbox，显式输入，不后台抓取 |
| Agent 角色 | .agents/roles/ 与 .agents/policies/；范围和验收显式声明 |
| 开发任务 | management/tasks/TAKEOVER_AND_BACKLOG.md；有边界、依赖、交付物和验收 |
| 测试与质量 | tests/、scripts/verify_environment.py、.github/workflows/、quality/reports/ |
| 版本发布 | management/releases/README.md；正式 tag 不移动，记录 commit 与兼容性 |
| UIM 实践反馈 | docs/roadmap/UIM_ACTION_MATRIX.md、management/feedback/（有真实导入时创建） |

跨会话操作：开始读取根目录四文件并核实 Git → ChatGPT 形成来源明确的需求/设计候选 → 人类或已授权流程批准 → Codex 实施与验证 → 更新状态和交接 → 中文提交 → 明确推送结果。

正式批准应记录批准主体、来源、内容摘要和适用范围；当前文本约定不提供密码学认证。需要讨论的架构选择交给 ChatGPT 评审，不能以任务规划替代审批。

HIST-001 评审入口：docs/research/HIST-001-历史能力复用评审.md、docs/research/HIST-001-capability-matrix.yaml、docs/architecture/历史框架迁移设计.md、docs/decisions/ADR-HIST-001-*（均为待批准草案）；后续候选计划 management/tasks/HIST-001-P0-P3候选计划.md。
