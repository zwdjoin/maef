# 核心契约草案 v0.1.0

## Knowledge

`id`、`category`、`source`、`source_ref`、`sha256`、`rel_path`、`state`、`proposed_target`、`created`。

生命周期：`CAPTURED → PROPOSED → APPROVED → PUBLISHED`。审批以真实 actor/evidence 记录，必须与源摘要匹配；发布操作禁止覆盖目标文件。需求/架构文件批准还应接入项目既有审查门禁，目前未完成。

## Task

`id`、`title`、`requirement`、`status`、`revision`、`updated`。

状态：CREATED / READY / LEASED / RUNNING / VERIFYING / DONE / FAILED / BLOCKED / CANCELLED。

- 通过 `expected_revision` 拒绝旧版本更新。
- `lease` 生成单调递增 fencing token；`start/verify/finish` 校验 token 和期限。
- 过期任务 `recover` 会作废旧令牌并进入 BLOCKED，由授权执行者决定是否重试。
- 完成时需非空的项目证据文件；并不能代替独立验收。

**状态分离：** UIM `engineering/tasks/` 仅为候选静态定义，不被自动导入 SQLite 或改变状态。

## Event + Outbox

状态事务同时创建 `events` 和 `outbox(PENDING)`；外部通知发送器尚未实现。事件记录的是操作事实，不是任务/产品验收通过的事实。

## Adapter

`.maef/framework.lock.json`：`framework/version/commit/status/approved/capabilities`。
`.maef/adapter.json`：映射 UIM 旧文件与 MAEF 状态文件。当前全为候选，`approved=false`，不得宣称兼容性已验证。

## Session Handover

至少有：`来源会话标识、日期、已确认事实、已批准/未批准状态、当前工作、下一步、证据路径、Git commit/branch`。ChatGPT 原聊天不会自动被完整收集。
