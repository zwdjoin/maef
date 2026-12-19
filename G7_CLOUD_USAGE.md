# G7 Cloud Codex 用量采集验证

状态：用量采集 `UNKNOWN`；本轮仅验证了 CLI 发起的最小 Cloud 执行和同一 Cloud thread 的 resume 行为。

## 已有 Cloud probe 与本轮实测

PR #124 已有 Cloud executor probe（Codex CLI `0.172.0-alpha.2`）：官方 `codex cloud list` 请求被 HTTP 403 `Domain forbidden` 拒绝；metadata-only app-server thread/list 初始化因 `state_5.sqlite` 无法打开而失败；该环境中标准 sessions/threads/history 目录未找到。该 probe 没读取 thread body、credentials 或对话内容。CLI 生成的 app-server protocol schema 可见 thread list/read、usage notification 和 account usage 字段声明，但这只是本地生成 schema，不等于已访问 Cloud Session 记录或稳定授权数据源。原始失败证据与摘要保存在 PR 现有 `docs/reports/g7/cloud-evidence/` 文件集。

本轮在当前 executor 环境另使用 Codex CLI `0.179.0`：

当前 `codex` CLI 提供 `codex exec --cloud --json`，没有可用的 `codex cloud` 子命令。带本地 sandbox、provider/profile/worktree 或 subagent 参数的尝试被 CLI 拒绝；最终仅执行一次不调用工具、不读写文件、返回固定短文本的最小 Cloud 任务，然后按 thread ID 恢复一次。Cloud thread ID 在 resume 前后相同，任务返回值分别为 `READY` 与 `RESUMED`。

两条 `turn.completed.usage` 均为全零，尽管模型确实产生了回答。因此这些字段不能解释为有效完整 Token 统计。本机 sessions 目录没有为该 Cloud thread 找到 rollout 文件。日志和最终文本见 `G7_CODEX_RAW_EVIDENCE/cloud-minimal.jsonl`、`cloud-resume.jsonl`、`cloud-minimal-final.txt`；原始 stdout/stderr 未改写。

## 结论

- CLI 版本：历史 Cloud probe `0.172.0-alpha.2`；本轮 `exec --cloud` probe `0.179.0`。两次是不同执行环境/任务，不合并推断。
- Cloud thread 创建与按 ID 恢复：本样本 `PASS`。
- Cloud 实际 Token 值：`UNKNOWN`；全零 usage 可信度不足。
- 云端 Session 持久化：`PARTIAL`；thread 可由 CLI resume，但未证实平台服务端保留完整事件原文或完整用量。
- Cloud 子 Agent 记录、模型、Token、缓存字段：`UNKNOWN`。
- 增量游标、断点采集恢复、去重：`UNKNOWN`。
- Cloud 平台托管数据接口：当前环境没有可用的 Cloud data connector/API；未访问未授权接口。

复用而非重跑了历史 403 和 app-server 失败实验；本轮额外的 0.179.0 最小 response/resume 证据见 `G7_CODEX_RAW_EVIDENCE/cloud-*`。

必须区分“在云端执行的 CLI 容器及其本地文件”和“平台托管 Codex Cloud 会话记录”。本轮只观察 CLI Cloud exec JSON，不能证明后一种数据源。下一阶段如要继续，应先取得官方支持的 Cloud task usage/export 接口及真实有用量样本；不得把全零当作零消耗。
