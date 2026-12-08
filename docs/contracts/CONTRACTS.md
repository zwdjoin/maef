# 核心契约草案 v0.1.0

## Knowledge

`id`、`category`、`source`、`source_ref`、`sha256`、`rel_path`、`state`、`proposed_target`、`created`，以及可选 `topic_id`/`title`/显式 `relations`。详细的字段、状态与兼容规则见 [KNOWLEDGE_RECORD.md](KNOWLEDGE_RECORD.md)。

生命周期：`CAPTURED → PROPOSED → APPROVED → PUBLISHED`，另有只读待查 `UNKNOWN`、经显式否决的 `REJECTED` 和显式标记的 `CONFLICT`。审批以 actor/evidence 记录，必须与源摘要匹配；发布操作禁止覆盖目标文件。actor/evidence 不认证账号身份或实施授权。需求/架构文件批准还应接入项目既有审查门禁，目前未完成。

`knowledge reconcile` 会识别受管捕获目录中具有 MAEF 文件标记但没有 SQLite 记录的孤儿文件；保留并报告，不删除、不自动注册或批准。新格式文件头包含来源引用、主题 ID 与标题及当前生命周期状态；旧文件头仍可读取，旧格式孤儿缺少来源引用，必须人工核对。文件快照与 SQLite 状态冲突时报告且不自动选边。对于 `APPROVED` 记录，仅当发布目标字节与当前已批准正文及 approval evidence 完全一致时，reconcile 才能幂等补记 `PUBLISHED` 及事件；目标冲突时停止且不覆盖。`PUBLISHED` 目标缺失或被修改时保留历史状态并报告，不自动重写。

## Task

`id`、`title`、`requirement`、`status`、`revision`、`updated`。

状态：CREATED / READY / LEASED / RUNNING / VERIFYING / DONE / FAILED / BLOCKED / CANCELLED。

- 通过 `expected_revision` 拒绝旧版本更新。
- `lease` 生成单调递增 fencing token；`start/verify/finish` 校验 token 和期限。
- 过期的 `LEASED` / `RUNNING` / `VERIFYING` 任务可通过 `task recover` 撤销旧 fencing token 并进入 `BLOCKED`；随后须由执行者依据当前任务/证据显式以最新 revision 转回 `READY`，再领取新租约。重复恢复、未过期租约恢复及旧 token 的 `start` / `verify` / `finish` 均拒绝。该机制不认证执行者身份，也不等于正式验收。
- 完成时需非空的项目证据文件；并不能代替独立验收。

**状态分离：** 消费项目的静态任务定义不被自动导入 SQLite 或改变正式状态。

## Event + Outbox

状态事务同时创建 `events` 和 `outbox(PENDING)`；外部通知发送器尚未实现。事件记录的是操作事实，不是任务/产品验收通过的事实。

## Adapter

`.maef/integration.json`：候选框架版本与源码提交记录；该文件与部署器的 `.maef/framework.lock.json` 分离。
`.maef/adapter.json`：包含项目标识和通用候选字段的适配记录；不会自动读取项目工程结构或推断接口。需由消费项目维护者审查适用性；未经接受和验证，不得宣称兼容。

## Session Handover

至少有：`来源会话标识、日期、已确认事实、已批准/未批准状态、当前工作、下一步、证据路径、Git commit/branch`。ChatGPT 原聊天不会自动被完整收集。
