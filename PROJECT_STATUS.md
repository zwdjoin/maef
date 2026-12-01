# MAEF 项目状态

## 当前方向

MAEF 维护为 Codex 原生多 Agent 研发协作Skill和少量确定性工程工具。框架工作由实际项目问题驱动；不把候选路线当作已批准任务。项目背景与使用边界见[`CONTEXT.md`](CONTEXT.md)。

## 当前交付基线

- 运行包版本：`maef-core 0.1.0`；该版本号不唯一标识源码，项目部署时同时记录SHA。
- 已有CLI、原生协作Skill、progress记录及其他现有能力继续保留。
- 本轮MAEF任务分支：`feature/unified-progress-recovery`，实现提交`f2875653f4fa3d7e83bf97f0f25c0f3f672de968`已推送到origin。PR/CI状态见后续交接更新。统一恢复入口、针对性测试、Skill同步和精简后的交接规则已实现；验证结果见`HANDOVER.md`。
- UIM恢复入口已做只读现场验证：识别`work`及缓存`origin/main`、16个主线新增提交，定位S1实现已在PR #5合入的mainline；交接中的历史SHA和分支无法在当前仓库核实，标记为差异待核对。UIM没有获批的下一项产品任务，因此未开展产品功能开发或验收。

## 入口

- UIM最小使用、验证与新会话恢复：[`docs/workflows/UIM_MVP_USAGE.md`](docs/workflows/UIM_MVP_USAGE.md)
- progress账本和恢复接口契约：[`docs/contracts/PROJECT_PROGRESS.md`](docs/contracts/PROJECT_PROGRESS.md)
- 通用协作流程：[`skills/maef-native-development/SKILL.md`](skills/maef-native-development/SKILL.md)及其`references/`
- 历史审计、复核和既有交付证据：复用`docs/`、`quality/reports/`中的现有记录；不复制为新的汇报目录。

## 本轮入口文档精简规模

入口文件精简前/后字节数：AGENTS.md 12,555 → 2,218；CONTEXT.md 11,304 → 1,602；PROJECT_STATUS.md 31,509 → 2,037；HANDOVER.md 33,158 → 3,258；维护Skill 10,971 → 10,582。原历史段落保留在Git历史，详细审计与验证仍在既有报告路径中；未删除必要规则。字节数不是Token测量或研发效率证明，没有可靠Token统计。
