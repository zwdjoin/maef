# 核心契约草案 v0.1.0

## Knowledge

`id`、`category`、`source`、`source_ref`、`sha256`、`rel_path`、`state`、`proposed_target`、`created`。

生命周期：`CAPTURED → PROPOSED → APPROVED → PUBLISHED`。审批以真实 actor/evidence 记录，必须与源摘要匹配；发布操作禁止覆盖目标文件。需求/架构文件批准还应接入项目既有审查门禁，目前未完成。

`knowledge reconcile` 会识别受管捕获目录中具有 MAEF 文件标记但没有 SQLite 记录的孤儿文件；保留并报告，不删除、不补造 `source_ref`、不自动批准。现有文件头未持久化 `source_ref`，因此无法安全自动重建对应记录。对于 `APPROVED` 记录，仅当发布目标字节与当前已批准正文及 approval evidence 完全一致时，reconcile 才能幂等补记 `PUBLISHED` 及事件；目标冲突时停止且不覆盖。`PUBLISHED` 目标缺失或被修改时保留历史状态并报告，不自动重写。

## Task

`id`、`title`、`requirement`、`status`、`revision`、`updated`。

状态：CREATED / READY / LEASED / RUNNING / VERIFYING / DONE / FAILED / BLOCKED / CANCELLED。

- 所有修改任务状态的入口都要求精确 `expected_revision`；比较与状态写入、revision 递增、成功事件/outbox 插入在同一 `BEGIN IMMEDIATE` 事务中。
- `lease` 仅接受 READY + 当前 revision + 非空 owner/正 TTL，创建下一 fencing token 并进入 LEASED。`start`、`verify`、`finish` 及从 LEASED/RUNNING/VERIFYING 发起的 transition，均要求同一事务内当前 revision、有效 token、匹配 owner 和未过期 Lease。RUNNING→VERIFYING 只能走 `verify` 专用入口；VERIFYING→DONE 只能走 `finish`。`owner` 是调用者声明并与 Lease 字段比较的标签，不是身份认证或权限隔离。
- `FAILED/BLOCKED -> READY` 还要求项目内 UTF-8 JSON 恢复证据，包含整数 `schema_version: 1`、`task_id`、当前阻塞事件的 `blocked_event_id`、`result: RESOLVED`、非空 `resolution`、`verified_by` 和带 UTC 时区的 `verified_at_utc`。成功事件保存路径、SHA-256、阻塞事件和声明字段。`verified_by` 是证据中的声明，不是身份认证；Task API 不证明外部条件真实解除。过期的 LEASED/RUNNING/VERIFYING 只能由 `recover` 在当前 revision、显式 `recovered_by` 和 Lease 确已过期时处理；它原子地递增 fencing token、使旧 owner/token 失效并进入 BLOCKED。再次执行需先以当前 revision 和恢复证据转回 READY，再获取新 Lease。
- 非法跃迁、缺失/错误 owner、旧 token、旧 revision、未过期 recover 或缺少/越界恢复证据均拒绝。拒绝操作不修改任务、revision、events 或 outbox；Task API 不生成拒绝事件，拒绝尝试须由调用方/宿主日志保留，不能描述为已由 Runtime 审计。成功状态变化与对应事件/outbox 原子提交。
- `tests.test_maef.TaskTests.test_task_transition_matrix_covers_every_edge_and_rejects_invalid_edges` 覆盖直接合法跃迁、全部不合法状态边，以及必须经 `verify` / `finish` 的两个专用跃迁；负向行同时断言任务、事件和 outbox 不变。
- CLI `lease/start/verify/finish/recover` 要求调用方显式携带当前 revision；执行态写入另需 owner/token，恢复另需 `recovered_by`。这是兼容性变更，旧调用需先读取最新任务再提交前置条件。
- 完成时仍需 #143 规定的当前 PASS Test Record 与非空项目证据文件；并不能代替独立验收。

**状态分离：** 消费项目的静态任务定义不被自动导入 SQLite 或改变正式状态。

## Event + Outbox

状态事务同时创建 `events` 和 `outbox(PENDING)`；外部通知发送器尚未实现。事件记录的是操作事实，不是任务/产品验收通过的事实。

## Adapter

`.maef/integration.json`：候选框架版本与源码提交记录；该文件与部署器的 `.maef/framework.lock.json` 分离。
`.maef/adapter.json`：包含项目标识和通用候选字段的适配记录；不会自动读取项目工程结构或推断接口。需由消费项目维护者审查适用性；未经接受和验证，不得宣称兼容。

## Session Handover

至少有：`来源会话标识、日期、已确认事实、已批准/未批准状态、当前工作、下一步、证据路径、Git commit/branch`。ChatGPT 原聊天不会自动被完整收集。
