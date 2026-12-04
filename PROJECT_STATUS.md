# MAEF 项目状态

## 2026-12-04 通用需求记录与状态对账（实现完成，待主线集成）

基于 PR #32 的 REQ-001 草案，在独立分支实现项目自有 Markdown 需求注册表的只读编号/状态/证据检查，并扩展 `progress check` 输出：账本状态有效性、任务完成状态、产品验收状态分开呈现。REQ-001 整体仍为 PROPOSED，仅通用状态管理与MAEF自身需求维护子范围获用户授权。消费项目需求留在各自仓库；未新增数据库或默认模板内容。MAEF状态对账见 `docs/requirements/README.md`，只将原有变更标为有来源、正式需求映射及验收未知，不从旧任务DONE推导需求VERIFIED。

本地Python 3.11隔离环境专项：需求校验器及状态转换/重复ID/状态映射用例通过；progress validity-vs-completion用例通过。全量pytest 228 passed、38 subtests、1 failed；唯一失败`test_worktree_ahead_of_remote_is_reported_without_switching`在干净基线与本分支同样失败，未改无关逻辑或降低门禁。排除该已证实基线失败后MAEF/进度套件64 passed、10 subtests。历史完整性、Skill同步、源码外wheel及CLI通过。本次最终核验时 PR #33 head 为 `0b62531e7a6acc469cb1ce599286ac27ee506f06`，其所有必需 CI 均通过；PR #32 产品草案作为 PR #33 直接父提交完整继承且内容继续在同一需求条目中。独立只读评审未发现本批新增阻断，但 GitHub Review 记录为 0；作者不能自我批准，仓库必需批准数虽为 0，仍须遵守用户授权边界。main 仍为 `5932470082fd395af48663df60e404d5f34b0bf4`，不包含本批需求记录；PR #32 保持开放，待 #33 集成后再决定关闭。未改变消费项目、REQ-001批准状态或产品验收。

进度拆分：通用实现已在PR分支完成；主线集成待评审及批准；真实ChatGPT新会话恢复、消费项目需求表试用和项目级验收尚未验证。集成后进入真实项目应用验证阶段，不扩展需求管理功能。

## 当前目标

维护独立通用的多 Agent 研发协作 Skill 和少量确定性工程工具。只根据实际问题改进框架，不将消费项目特定事项作为 MAEF 的强制前置或发布条件。

## 当前基线

- 源码与版本状态以当前仓库 Git 分支、提交及工作区为准；包版本号不唯一标识源码。
- 本轮框架与消费项目解耦已实现并完成本地验证；工作分支与交付状态见 `HANDOVER.md`。
- MAEF 的功能验证不等于任何消费项目的兼容性验收、产品验收或正式发布。

## 2026-12-02：项目自主协作与恢复改进

本轮已完善现有 MAEF Skill 与项目任务/进度/交接模板：按项目现状选择最小协作能力，只从项目权威任务源挑选已授权且依赖满足的任务，并在当前会话允许范围内持续推进。没有新增调度器、数据库或消费项目配置，也不承诺后台持续运行。任务状态及修订见 `.maef/progress.json`；当前 worktree、提交和验证以最新 `HANDOVER.md` 为准。

只读消费项目核对显示：具体项目可能要求通用Skill/进度记录之外的正式调度、租约、独立工作区、评审和验收凭据。MAEF不替代这些项目规则；未满足时不应启动受影响任务。案例证据留在隔离验证报告，不进入默认模板或产品代码。

## 入口

- 通用协作与恢复：[MAEF 原生协作 Skill](skills/maef-native-development/SKILL.md)
- 项目边界：[CONTEXT.md](CONTEXT.md)、[架构说明](docs/architecture/ARCHITECTURE.md)
- 进度与恢复接口：[PROJECT_PROGRESS 契约](docs/contracts/PROJECT_PROGRESS.md)
- 部署与升级：[PROJECT_DEPLOYMENT 契约](docs/contracts/PROJECT_DEPLOYMENT.md)
- 可选消费项目案例：[examples/consumers/README.md](examples/consumers/README.md)
