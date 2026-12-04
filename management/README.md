# MAEF 工程管理与知识入口

本页说明 MAEF 自身的 Git 文档协作入口，不是自动化管理器已实现的证明。消费项目需求、任务、授权和验收由各项目仓库自行管理。

| 管理领域 | 入口及记录规则 |
|---|---|
| 远景与边界 | `docs/vision/VISION.md`、`docs/architecture/ARCHITECTURE.md` |
| MAEF 需求 | `docs/requirements/README.md`；仅MAEF自身需求。通用规则和只读检查见同文，不存消费项目需求 |
| 研究与验证 | `docs/research/README.md`、`docs/verification/`；原始结果按现有报告位置保存 |
| 架构决策 | `docs/decisions/README.md`；区分候选与批准状态 |
| 知识归档 | `knowledge/inbox/`、`knowledge/sessions/`；显式输入，不后台抓取 |
| Agent 协作 | `.agents/roles/`、`.agents/policies/`；范围与验收明确声明 |
| MAEF 开发任务 | `management/tasks/`；仅放当前获授权的 MAEF 任务 |
| 测试与质量 | `tests/`、`scripts/verify_environment.py`、`.github/workflows/`、`quality/reports/` |
| MAEF 版本发布 | `management/releases/README.md`；记录源码提交与兼容性 |
| 消费项目案例 | `examples/consumers/`；可选历史材料，不进入框架默认流程 |

跨会话研发先核对仓库状态、分支、Worktree、未推送提交和最新交接，再按需读取规则与任务。需求和设计结论须记录来源；正式批准应有明确主体及适用范围，不能以任务规划代替审批。

历史实现恢复资料位于 `historical/` 与 `docs/restoration/`，默认不作为运行入口；只有当前问题需要时再读取。
