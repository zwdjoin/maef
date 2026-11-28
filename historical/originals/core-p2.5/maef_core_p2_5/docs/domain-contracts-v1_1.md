# 01. 领域对象与唯一权威来源

| 领域对象 | 唯一职责 | 权威来源 | 修订原则 |
|---|---|---|---|
| RequirementRevision | 不可变行为期望、验收、边界、来源 | 项目 `requirements/revisions/REQ-NNN/rN.yaml` | 批准后不能原地改变 `content`；新行为使用新修订 |
| ChangeRequest | 提案和多需求 before/after 差异 | 项目 `requirements/changes/` | 批准绑定 `proposal_digest`；任何语义改变需重新批准 |
| Decision | 对精确 subject + digest 的授权事实 | 项目决议引用 + **外部可信 proof** | `actor.kind=human` 在 YAML 中**不构成真实审批** |
| Baseline | 固定需求修订 + SHA + 创建时框架快照 | 项目 `requirements/baselines/` | 封存后不可改变 `manifest` |
| Release | 对外交付的代码、工件与测试证据 | 项目 Release manifest、Git tag | 不代替 Baseline；实际构建单独记录 |
| TaskDefinition | 不可变任务内容、依赖、目标、需求绑定 | 项目 `work-items/tasks/` | 重规划生成新 Task ID；不能覆盖正在执行的版本 |
| TaskExecution | 同一任务的一次执行生命期、权威状态 | 项目 SQLite | 通过 Command 事务修改 |
| AgentAttempt | 一次 Worker 执行的凭据、租约、Runner、结果 | 项目 SQLite | 重试新增 Attempt；不覆盖前一尝试 |
| Event | **已提交**业务事实 | 项目 SQLite append-only | 不用于发起命令 |
| Command | **希望发生的**状态更新操作 | 项目 Coordinator 入口，DB 幂等记录 | actor/expected_version/idempotency 必须核验 |
| Outbox | 已持久化、待对账的外部操作意图 | 项目 SQLite | 独立重试与回查；不保证外部 exactly-once |
| Evidence | 与版本绑定的测试/审计产物摘要 | 项目元数据 + 受控工件存储 | 不能自证真实审批或业务验收 |
| Relation | 跨对象正向追踪边 | 项目 `relations/` | 不重复写 `parent_id` 和任务 `depends_on` |
| FrameworkLock | 版本/契约/Runner 能力约束 | 项目 `.multiagent/framework.lock.yaml` | 新工作须与当前锁匹配；历史 Baseline 自带快照 |

## 核心身份与关系

- 稳定身份：`(project_id, kind, id)`。
- 内容身份：`(project_id, kind, id, revision, content_digest)`。需求显示为 `REQ-003@r2`。
- `content_digest` 严格用于绑定 `content` 字段；`governance_status`、审批文件 ID 及时间戳不包含在需求正文摘要里。
- Requirement 的父级唯一来源：`content.parent_id`。`parent_of` 不允许在 Relation 再写一份。
- Task 的任务依赖唯一来源：`definition.depends_on`。Relation 不保存 Task→Task `depends_on`。
- 需求间 `depends_on`、`supersedes`、`conflicts_with` 使用 Relation。
- `implemented_by`、`verified_by` 可以跨需求修订引用设计、任务和证据。
- 同一 ID 的已批准修订不因为当前最新修订是草稿而被降级为草稿。旧需求被新修订替代是一条**关系事实**，不是删除旧内容。

## 工作流控制

探索 `analysis/spike` 可以没有 Baseline 和批准需求，但必须授权执行范围；正式 `design/development/test/integration/bugfix/review` 绑定 `sealed` Baseline 及已批准的明确修订。

## Digest 规范

为避免自引用，签批对象的 SHA-256 只计算 `content` / `proposal` / `manifest` / `definition` 的规范化 JSON；摘要字段、签批 ID 和治理状态不参与正文哈希。正式实现应制定跨语言 JSON Canonicalization 规范（建议采用 RFC 8785），当前 P0 示例仅保证提供的 Python 实现与 YAML 样例相互一致。不同语言**不得假设**当前 Python JSON 序列化字节与标准 JCS 完全一致。

若要从 P0 Python 方案升级到 JCS，应当显式切换摘要算法标识或 schema 版本，**不能重算历史已签批内容并悄悄覆盖摘要**。
