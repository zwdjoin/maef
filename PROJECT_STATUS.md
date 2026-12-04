# MAEF 项目状态

## 2026-12-04 独立恢复验证及持续记录要求（文档批次）

独立 ChatGPT 新会话报告以 main `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 恢复产品规划上下文，通过报告评审；证据摘要及限制见 [REQ-001](docs/requirements/README.md)。下方旧记录的恢复待验证状态由本结论更新。REQ-001 整体仍为 PROPOSED，Codex 消费闭环、消费项目验收及完整工程现场恢复未完成。用户确认每项研发活动完成须主动持久化成果及证据，不依赖提醒；通用 Skill 落实和闭环验收待 Codex 完成。本批仅文档，无产品代码修改。

## 2026-12-04 通用需求记录与状态对账（实现及主线集成完成，实际应用待验证）

基于 PR #32 的 REQ-001 草案，在独立分支实现项目自有 Markdown 需求注册表的只读编号/状态/证据检查，并扩展 `progress check` 输出：账本状态有效性、任务完成状态、产品验收状态分开呈现。REQ-001 整体仍为 PROPOSED，仅通用状态管理与MAEF自身需求维护子范围获用户授权。消费项目需求留在各自仓库；未新增数据库或默认模板内容。MAEF状态对账见 `docs/requirements/README.md`，只将原有变更标为有来源、正式需求映射及验收未知，不从旧任务DONE推导需求VERIFIED。

本地 Python 3.11 隔离验证：定向需求校验、状态转换/重复ID/状态映射和 progress validity-vs-completion 用例通过；全量 pytest 228 passed、38 subtests、1 failed。唯一失败`test_worktree_ahead_of_remote_is_reported_without_switching`在干净基线与本分支均以`StopIteration`失败，原始输出见`quality/reports/requirement-management-20261204/`；未改探测逻辑、未跳过测试或降低门禁。排除该已证实基线失败后MAEF/进度套件64 passed、10 subtests。历史完整性、Skill同步、源码外wheel及CLI通过。

PR #33 最终 head `2ad70a53d841fc32aed33d9cf4493727994fd3af` 通过所有必需 CI 及独立只读技术复核，并以 merge commit `8fcb34fb72188f9d6ddb229f477a28c48f46ac6b` 集成到 main；PR #32 原始提交是该集成提交祖先，其有效需求和产品知识已进入 main，GitHub 状态为 MERGED。主线合并后 base 3.11/3.12/3.13、contracts 3.11/3.12/3.13 和 document-contract 检查全部成功。REQ-001 仍为 PROPOSED；仅通用需求状态管理及 MAEF 自身状态维护子范围实施并集成。真实 ChatGPT 新会话恢复、Codex 消费需求闭环及消费项目实际应用验收仍未验证。未修改消费项目。

进度拆分：通用功能实现完成；main 集成完成；真实 ChatGPT 新会话恢复、Codex 消费需求、消费项目需求表试用和项目级验收尚未验证。下一阶段进入真实应用验证，不扩展需求管理功能。

真实应用验证已开始：对一个现有项目自有需求文档执行只读 CLI 检查，因该文档不使用 MAEF 注册表要求的`## REQ-...`标题而返回`INVALID`/进程退出码1；没有自动转换或写入项目文件，项目 HEAD、工作区和目标文件摘要前后不变。该探针同时发现 INVALID 结果此前虽在 JSON 中为1，CLI进程却退出0；已在后续独立PR修复并添加回归测试。修复后对真实文档的结构性 INVALID 返回码与 JSON 一致。该结果是格式兼容探针，不是需求验收；实际项目适配仍需由项目维护者按本项目规则决定是否建立注册表入口。

修复已通过 PR #35 合入；PR head `becbddbbbd884f48223a1501e4fa7bc532324608`，main merge commit `c2cab3e4204ad5e25d0c6def29f124921958f0f2`。需求校验专项 3 项通过，MAEF/进度相关回归 64 passed、1 项已证实的 Worktree 基线失败；Skill同步工具与11项同步测试通过。PR必需CI及该主线提交的七项CI均通过。以上不改变真实产品文档格式不兼容的结论，也不构成项目需求验收。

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
