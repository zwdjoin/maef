# MAEF 项目状态

## 当前目标

维护独立通用的多 Agent 研发协作 Skill 和少量确定性工程工具。只根据实际问题改进框架，不将消费项目特定事项作为 MAEF 的强制前置或发布条件。

## 当前基线

- 源码与版本状态以当前仓库 Git 分支、提交及工作区为准；包版本号不唯一标识源码。
- 本轮框架与消费项目解耦已实现并完成本地验证；工作分支与交付状态见 `HANDOVER.md`。
- MAEF 的功能验证不等于任何消费项目的兼容性验收、产品验收或正式发布。

## 2026-12-02：项目自主协作与恢复改进

正在完善现有 MAEF Skill 与项目任务/进度/交接模板：按项目现状选择最小协作能力，只从项目权威任务源挑选已授权且依赖满足的任务，并在当前会话允许范围内持续推进。该规则不新增调度器、数据库或消费项目配置，也不承诺后台持续运行。当前任务状态及修订见 `.maef/progress.json`；当前 worktree、提交和验证以最新 `HANDOVER.md` 为准。

UIM 仅作只读兼容核对：其正式执行规则要求 MAEF 调度、租约/fencing、独立 worktree、评审和验收凭据。MAEF Skill/进度记录可指导识别这些条件，但不提供完整的正式任务调度/验收链；无获批且条件齐备的任务不应启动。核对记录位于 `quality/reports/MAEF-PHASE1/`，不进入框架默认模板或产品代码。

## 入口

- 通用协作与恢复：[MAEF 原生协作 Skill](skills/maef-native-development/SKILL.md)
- 项目边界：[CONTEXT.md](CONTEXT.md)、[架构说明](docs/architecture/ARCHITECTURE.md)
- 进度与恢复接口：[PROJECT_PROGRESS 契约](docs/contracts/PROJECT_PROGRESS.md)
- 部署与升级：[PROJECT_DEPLOYMENT 契约](docs/contracts/PROJECT_DEPLOYMENT.md)
- 可选消费项目案例：[examples/consumers/README.md](examples/consumers/README.md)
