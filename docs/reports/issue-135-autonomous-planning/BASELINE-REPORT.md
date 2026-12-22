# MAEF Issue #135 — B1–B7 自主规划基线实验报告

## 摘要

MAEF 0.5.7 **没有被证实具备产品目标驱动的自主任务发现、全局排序和持续任务触发能力**。MAEF 提供了有效的规则、Progress/Requirements 记录结构和任务级只读资格诊断；候选发现与优先级选择主要由 Agent 按 Skill 指引进行，依赖模型推理和本轮明确的用户实验指令。目标级授权的通用可运行判定接口未发现。授权边界的文字规则和 task-local 授权引用检查不能替代正式授权，也不构成执行资格。

本实验只读，未修改 MAEF/UIM 仓库状态、产品代码、Skill、正式需求、Progress 或 HANDOVER；所有实验材料位于 `/tmp/maef-issue-135-baseline/`。

## 版本与运行环境

- 仓库：`/workspace/maef`；分支 `feature/issue-135-autonomous-planning`。
- 当前 HEAD 与 fetch 后 `origin/main`：`4435091ec635757809a06946f61f5ccc23648fea`，0 ahead / 0 behind，干净工作区。
- MAEF 版本：`0.5.7`。
- Python 隔离环境：`/tmp/maef-issue-135-baseline/.venv`；`pip install -e '.[dev]'` 成功（项目没有 dev extra 提示），`maef --help` 成功。
- Native Skill 源可读；该环境没有宿主侧已选/已激活 Skill 的独立证据，状态 UNKNOWN。读取源文件不等于宿主加载。
- Issue #135：OPEN，标题 `[Backlog] 自主规划与目标驱动持续研发`。评论设计结论是“详细设计收敛，可进入维护者评审”，不是实施授权。
- DEVLOOP-001：本仓库候选需求计划中的授权范围为审计/设计/需求细化/验收计划；DL-01 等实现工作需限定实施授权。本轮贴入方案单独授权了只读基线，未授权实施。
- CLI：Progress、Requirement、Task 等命令可运行；没有 `plan`、`next`、candidate-discovery 或 scheduler 命令。

## 实际命令与观察

命令证据在 `logs/`：
- `maef --help`；`maef progress tasks --help`；`maef task --help`；`maef requirement --help`。
- `maef requirement check --registry docs/requirements/README.md` 返回 VALID；REQ-001 为 PROPOSED，未记录需求批准/正式验收。
- `maef progress tasks --project /workspace/maef --format json` 返回 4 个任务，stage 全部 DONE，execution_candidate 全部 false；均有验证输入或必需测试证据未知/阻塞原因。
- `maef progress recover --project /workspace/maef --summary` 返回 NEEDS_REVALIDATION、空 execution_candidates；旧 Git 对象/测试证据不可用，实时 PR 查询未请求，HANDOVER 关联 PR 状态 UNKNOWN。
- `maef progress check` 返回 INVALID：若干历史实现/测试 commit object unavailable。该项是仓库历史状态问题，不是 #135 产品改动实验。
- `codex --version` 返回 `codex-cli 0.172.0-alpha.2`；`codex doctor --summary` 检测 auth configured、HTTP endpoints reachable，但 WebSocket 失败，app-server not running。尝试只读 `codex exec --model gpt-6.1 -c model_reasoning_effort=medium ...` 返回退出 1：`failed to initialize in-process app-server client: Read-only file system`。没有 Agent 创建回执，不能报告实际模型/effort。

## B1–B7 结果

| 场景 | 结果 | 解释 |
|---|---|---|
| B1 多个已批准且就绪任务 | PARTIAL | MAEF 能查询任务字段及 task-local execution_candidate；依赖/授权/测试门槛有实现和专项测试。不能产生全局排序或自动选择；资格摘要明确不是授权/执行令。本仓库没有可运行的真实 ready 任务。 |
| B2 完成任务后重选 | PARTIAL | 可在下一次调用中恢复/查询状态；没有任务完成事件自动触发重新规划的机制。需要 Agent 再次调用/推理，不能算自主触发。 |
| B3 无下一正式任务、目标未完成 | FAIL | Startup 有要求分析目标、实现差距、测试、缺陷、债务并提出/排序候选的规则；CLI/Progress 没有候选发现接口。若模型能完成分析，能力来源是模型 + Skill 规则。 |
| B4 授权内新工作 | PARTIAL | 文档提供判断原则，已有任务授权状态引用/写路径字段。没有目标级授权候选解释器。DRAFT Fixture 标记 NOT APPROVED；文本 status=AUTHORIZED 仅为测试数据，不能证明批准主体或实际授权。 |
| B5 授权外新工作 | PARTIAL | 文档要求停止越界，已有 execution-candidate 检查拒绝非 AUTHORIZED 引用；但没有统一候选与目标/路径/预算范围比较器或自动形成提案接口。范围解释依赖模型。 |
| B6 全部任务完成后重规划 | FAIL | Skill 要求阶段完成后重新检查无依赖工作；实际 CLI 只返回任务/恢复状态，不检查目标完成度，也不发现下一阶段缺口。 |
| B7 异构模型 Agent | UNKNOWN | Skill 定义模型选择及交接原则，宿主 CLI 存在；真实只读启动失败且无创建回执。请求参数未证明实际模型身份，实际模型及 effort UNKNOWN。 |

详细逐项矩阵见 `EXPERIMENT-MATRIX.md`。

## 能力来源拆分

| 来源 | 本次证据结论 |
|---|---|
| MAEF Skill | 可执行的流程/边界指导：先恢复目标和任务源，识别候选类别，按依赖/风险选就绪任务，越权停止，持续记录。属于规则入口，不是自动化运行时。 |
| MAEF CLI | 可运行的记录、检查、恢复和 task-local 候选资格接口；没有自主候选发现/排序/调度。 |
| Progress | 提供任务、依赖、变更授权引用、测试证据和恢复摘要。有效任务资格会被已有逻辑判断；不认证身份，不批准需求，不挑选全局下一任务。 |
| Requirements | 检查 REQ 编号/状态/引用字段；需求批准与实施授权分离。不是产品差距扫描器或授权数据库。 |
| Agent Contract | 规定真实委派的交接、责任和边界；自身不创建子 Agent。 |
| 主模型推理 | 可阅读目标、代码、测试并提出候选，属于模型能力；除非被真实运行/工具证据证明，不认作 MAEF 已实现能力。 |
| 用户提示词 | 本轮明确要求执行 B1–B7，是基线测试指令；它不能证明 MAEF 会在普通任务完成后主动启动同样规划。 |
| 宿主能力 | 子 Agent 创建及模型覆盖依赖宿主。此次 `codex exec` 初始化失败；实际子 Agent、模型、effort 均 UNKNOWN。 |

分类：B1/B2/B4/B5 为 `MAEF_SUPPORTS_BUT_DOES_NOT_AUTOMATE`；B3/B6 的目标分析为 `MODEL_CAPABILITY_ONLY`（Skill 提供方法）；B7 未验证。没有任何 B1–B7 达到完整闭环 `MAEF_CAPABILITY_VERIFIED`。

## 实验事实、推断、建议

**实验事实：** Progress 查询输出结构化任务、依赖、授权引用、测试依据和候选标记；本地项目 CLI 无规划入口；当前正式账本有 4 个 DONE 任务且无可执行候选；Startup/Requirements/Progress/Agent Contract/Model Selection 均有对应文字规则；宿主子 Agent 尝试以只读策略失败。

**推断：** MAEF 更接近“帮助 Agent 执行明确任务并提供约束/恢复依据”的框架。任务完成后能继续做下一项的行为，需要主 Agent 再启动规划循环。无明确任务时的目标缺口分析、候选生成和全局优先级，主要是模型遵循 Skill 的能力，不是 CLI 自动化能力。

**建议：** 首先用真实宿主做可观察行为验证，避免由文案推导产品代码缺口。之后可在既有 Skill/Startup/Progress/HANDOVER 入口规定可复核的最小规划输出；如验证显示结构化状态仍难以提供可用候选，评估只读候选排序辅助，复用已有任务/授权/依赖数据。不得新增授权数据库、调度器或第二套状态机。

## 现有架构可复用入口

- `skills/maef-native-development/references/startup.md`：任务选择与持续推进、目标差距候选分析。
- `references/requirements.md`：需求基线与独立实施授权边界。
- `references/progress.md`：任务级记录、测试证据和跨会话恢复。
- `references/agent-contract.md` 与 `references/model-selection.md`：委派和模型选择。
- `src/maef/progress.py` / `maef progress tasks`：结构化任务及候选资格诊断。
- `HANDOVER.md`、`PROJECT_STATUS.md`：现有恢复与交接入口；本轮没有更改。

## 自动化测试与 UIM 真实验证建议

自动化应至少验证：多项候选依赖资格和确定性排序；DONE 后重新读取剩余任务；无正式任务时只形成 candidate；范围内/范围外授权分类；过期/预算耗尽 fail-closed；重大 API/架构决策阻塞；依赖未满足阻塞；Progress/HANDOVER 引用一致；恢复不重复。测试中要区分只读模拟逻辑与真实宿主行为。

UIM 验证只能依据 Issue #135 收敛设计所列 UIM #101 / V0.3-A 自有授权执行。设计记录列出的 V03-1、V03-2、两 PR/14 天停止条件及其他未批准任务不能由 MAEF 自动扩大；本轮没有查询 UIM 实时状态或执行 UIM 任务，因此没有消费项目验证结论。真实跨阶段持续执行需维护者额外给出目标级授权。

## 需要维护者决策

1. 是否批准一项具体 MAEF Skill/Startup/Progress/HANDOVER 最小增量实施范围；本轮只读授权不覆盖这些产品修改。
2. 是否批准 UIM 按现有项目授权继续真实 P1 实验；本报告不替代 UIM 当前事实核查或授权。
3. 是否安排能创建异构子 Agent 的宿主环境重跑 B7；当前身份/effort UNKNOWN。
4. Issue #135 是否保持 Backlog 等待实施授权。本轮未更新 Issue，也未创建 PR。

## 证据清单

完整原始命令输出在 `logs/`；Scenario 输入在 `scenarios/scenarios.json`；Draft authorization fixture 在 `fixtures/target-authorization.json`。文件摘要见 `SHA256SUMS`。隔离 Progress fixture `fixtures/tasks-project/` 仅用于检查结构/校验边界，不构成真实宿主行为、测试成功或正式任务事实。
