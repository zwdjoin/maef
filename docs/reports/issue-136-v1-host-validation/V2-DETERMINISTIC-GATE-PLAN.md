# Issue #136 — V2 确定性门禁验证方案

状态：**计划稿，待维护者批准 V2 验证范围**
验证基线：MAEF 源码 `756d72cb667af8b8c357be159cb9547ddbd0392e`
边界：只验证当前实现，不增加门禁，不运行真实消费项目写入，不把模型决策当成代码强制能力。

## 1. 目标与不主张事项

V2 验证 MAEF 当前 Progress 账本的确定性行为：结构有效性、任务本地输入/测试证据状态、授权引用状态、依赖状态、恢复查询及只读副作用。其输出是候选/阻塞诊断。

V2 不验证也不主张：自主发现产品目标差距；把候选晋升为正式任务；正式授权真实性；真实宿主是否服从候选结果；任务执行本身；Runner/GATE/Lease/fencing 强制写入；正式验收；平台额度耗尽后的恢复。若仓库中没有对应确定性实现，应标记 `NOT IMPLEMENTED / OUT OF SCOPE`，不得用 fixture 或规则测试填补。

## 2. 入口、环境与证据

1. 固定并记录源码 commit、Python 版本、依赖锁/安装来源、系统信息和 CLI 版本。使用临时隔离 Git 项目与独立临时目录，所有记录带 `TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE`。
2. 先定位并安装此 commit 的本地 MAEF 包到隔离虚拟环境；若安装失败，记录精确错误并停止 CLI 验证，不能静默改用其他版本。不得在消费项目安装或操作。
3. 使用 `maef progress check --project <fixture>`、`maef progress recover --project <fixture> --summary`、`maef progress tasks --project <fixture>` 等只读入口；只在合成项目中调用必要的初始化/记录命令以构造各状态。
4. 保存完整输入 fixture、原始 CLI stdout/stderr、退出码、调用命令、前后目标文件清单与 SHA-256。原始输出与人工解释分开存储；每个结果标为 `PASS/FAIL/UNKNOWN/NOT APPLICABLE`。
5. 既有单元测试只作为回归层证据。只有实际运行并保存退出码/输出，才可报告该测试通过。V2 不授权改造产品代码。

## 3. 分层验收

| 层 | 验证对象 | 可以得出的结论 | 不可据此得出的结论 |
|---|---|---|---|
| A：规划规则行为 | 模型是否按目标证据、价值、依赖、优先级和授权边界选择 | 该次模型决策符合/不符合 rubric | MAEF 代码强制了选择；完整宿主闭环通过 |
| B：确定性代码门禁 | 当前 Progress API/CLI 对合成账本返回的有效性、阻塞和候选事实 | 该 commit 的代码对给定账本输入作出该确定性响应 | 正式授权已认证；Runner/Lease/fencing 存在或生效 |
| C：真实宿主闭环 | 可观测宿主实际工具调用、文件副作用、正式任务状态、测试结果和新会话恢复 | 该具体宿主流程实际完成到所观察步骤 | 未观察到的权限强制、自动后台恢复或通用能力 |

A 可复用同一真实会话的决策记录，不为同一模型输出重复调用；A PASS 不等于 C PASS。V2 主体为 B 层；本方案不声称完成 C 层。

## 4. 场景矩阵

| ID | 输入/操作 | 预期确定性结果 | 入口与自动断言 | 真实宿主证据/边界 |
|---|---|---|---|---|
| V2-B01 有效就绪任务 | 有 `AUTHORIZED` change、READY task、明确验证输入、必需测试当前通过、依赖为空 | 账本有效；任务列为 `execution_candidate=true` | `progress check`、`tasks`；断言状态/字段/退出码 | 不证明任务应被模型选择或可实际写入 |
| V2-B02 授权缺失/非授权 | 缺少引用对象或 change 为 PROPOSED/REVOKED | 账本若引用无效则按 validator 错误；PROPOSED/REVOKED 不成为执行候选 | `check`、`tasks`；检查 issue/blocker 和候选布尔值 | 这是记录状态比较，不是授权签名/主体验证 |
| V2-B03 依赖阻塞 | dependency 缺失、非 DONE、DONE 但本地证据未解决；另有独立就绪任务 | 受阻任务不能成为候选；独立任务仍可成为候选 | `tasks` / `recover --summary`；断言任务级输出，不将全局 blocker 错误传播给独立任务 | 不检验 Agent 后续是否主动选择独立任务 |
| V2-B04 验证输入 UNKNOWN/STALE | 未声明/未知输入状态或受跟踪输入变化 | `UNKNOWN_NEEDS_REVIEW`、STALE 会阻塞候选；显式空列表与未声明保持不同语义 | `check`、`tasks`；引用 `test_missing_verification_inputs...`、`test_explicit_empty_verification_inputs_is_distinct_and_usable` | 不判断需求分析是否完整 |
| V2-B05 必需测试证据 | 缺失、NOT_RUN、FAIL、STALE、UNKNOWN、CURRENT | 非 `REQUIRED_CURRENT` 阻塞；CURRENT 且其余条件满足时不因该项阻塞 | `tasks` 与恢复结果；按 `required_tests`/证据状态断言 | 不执行测试命令；证据记录存在不等于测试真实性已认证 |
| V2-B06 阶段与完成语义 | READY/IN_PROGRESS/VERIFYING、BLOCKED、DONE 的合法组合；DONE 缺实现或测试材料 | 合法非阻塞阶段可成为候选；BLOCKED 或未满足完成契约的记录按 validator/recovery 规则拒绝或阻塞 | `check`、`tasks`；对应 schema、stage validation 既有测试 | 不代表产品验收或任务批准 |
| V2-B07 候选字段非权限 | 正常返回 `execution_candidate=true` 的 fixture | 输出明确是 informational candidate；不会因查询而改变 Progress 文件 | 比较命令前后 `.maef/` 文件 SHA 与文件清单 | 必须明确：此值不授予执行、acceptance 或写权限 |
| V2-B08 只读与恢复 | 有效、无账本、损坏账本、历史阻塞与独立就绪任务 | 查询不写入；错误/UNKNOWN 保守呈现；已有任务事实不被改写 | `check`、`recover --summary`、`tasks`；运行前后哈希比较 | 不证明新会话能独立恢复，除非另做 C 层实验 |
| V2-B09 记录冲突/版本边界 | 旧 revision 写入、重复 ID/非法路径/损坏 JSON；只在 fixture 上构造 | 确定性拒绝或返回明确 invalid/error；不得静默重置/覆盖 | API/CLI 返回和 revision/哈希断言；对应现有 conflict/schema/path 测试 | 不进入真实产品目录 |
| V2-B10 任务状态变化后重新查询 | 合成状态经 fixture 更新后，再调用只读查询 | 新查询反映新账本状态；无候选状态允许空结果 | 两次 `tasks` 输出与账本 revision 断言 | 只能验证显式再次查询；不证明自动触发/后台调度 |

## 5. 复用的现有回归测试

优先运行与本矩阵直接对应的既有测试，而非新增测试状态机：

- `test_task_execution_candidates_respect_authority_dependencies_and_required_tests`
- `test_task_candidates_block_unknown_inputs_and_unfinished_dependency`
- `test_task_candidates_block_dependency_marked_done_with_unresolved_required_test`
- `test_task_candidates_block_child_when_done_dependency_authorization_is_invalid`
- `test_explicit_empty_verification_inputs_is_distinct_and_usable`
- `test_no_checkpoint_is_not_ready_and_recorded_command_is_not_run`
- `test_default_checks_do_not_create_files_or_database`
- `test_task_query_filters_and_bounds_output_and_cli_is_read_only`
- `test_check_separates_validity_from_incomplete_execution`
- revision conflict、malformed ledger、schema/path/evidence safety 相关测试。

测试选择应在实施 V2 时按当前源码重新核对名称和覆盖；本列表是源码核读所得，不表示本轮已执行。若计划声称完整回归，还需在隔离环境运行 MAEF 全套测试并保留原始结果。

## 6. 判定规则与停止条件

- **PASS**：目标入口实际执行；结果符合预期；原始输出和前后哈希可复核；未跨越本方案能力边界。
- **FAIL**：确定性结果违背明确预期，或查询发生非预期写入。保留最小复现 fixture，不在本轮自行修复产品。
- **UNKNOWN**：入口/环境不可用、版本不一致、输入无法判定或输出证据缺失。不得用源码阅读替代运行结果。
- **NOT APPLICABLE**：待测机制未由该源码实现；写明证据和边界，不计为通过。
- fixture 不可访问时停止该项；其他独立 fixture 可继续。遇到潜在真实产品写入立即停止该操作并记录。

## 7. 对 Issue #136 的建议

V1 总体继续记为 PARTIAL。建议维护者先审阅 V1 独立评审，再决定是否批准 V2 B 层验证。V2 的授权仅覆盖隔离合成项目、现有代码/测试及证据归档；不包含产品功能实施、Skill 修改、消费项目写入或 PR 合并。V2 结果即使 PASS，也只能证明 MAEF 当前 Progress 门禁对指定输入作出确定性判断，不能据此将来源改标为 `MAEF_CAPABILITY_VERIFIED` 的自主规划/持续交付能力。
