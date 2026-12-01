# MAEF 项目上下文

MAEF 定位为 Codex 原生多 Agent 研发协作 Skill 加少量确定性工程工具。以实际产品开发效率为目标，不建设完整自主研发管理平台；优先复用宿主和项目已有能力，功能扩展由真实项目问题驱动。

## 维护边界

- MAEF 与 UIM 使用独立 Git 仓库。框架沉淀通用方法；UIM业务数据、授权、强制验收规则留在UIM仓库。
- 固定试用基线为`maef-core 0.1.0`、SHA `db21bb9dba19f602908c9c6dd04ec6fe302a1a99`（PR #13合并，Python/Docs CI曾通过）。包版本不唯一标识源码；任何当前功能结论以本地/远程实际SHA与验证为准。
- 用户确认方向不自动批准具体功能、ADR、公共接口、数据库、生产部署、仓库保护或UIM改动。安全、质量门禁、评审和验收规则不因轻量化而降低。
- 旧候选路线和历史审计不是执行队列；除真实阻断外不主动开启框架批次。历史资料保留在现有`docs/`、`quality/reports/`及Git历史中，按需查阅。
- 当前运行基线记录在`PROJECT_STATUS.md`。最小UIM接入、运行和恢复方式见[`docs/workflows/UIM_MVP_USAGE.md`](docs/workflows/UIM_MVP_USAGE.md)；progress账本契约见[`docs/contracts/PROJECT_PROGRESS.md`](docs/contracts/PROJECT_PROGRESS.md)。

## 使用提示

消费项目应显式读取维护Skill；安装包包含Skill不代表宿主已自动加载。MAEF版本号不足以辨别源码，记录运行版本时同时记录Git SHA。文档或工具同步不自动升级消费项目，也不改变其授权和验收状态。
