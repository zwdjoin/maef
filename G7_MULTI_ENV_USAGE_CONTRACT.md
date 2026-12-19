# G7 多环境用量采集统一数据契约（草案 v1）

状态：本轮采集原型契约；尚未作为 MAEF 稳定公开 API。Mac Codex CLI 0.179.0 本地 rollout 已实测到逐响应 token record，并在原型中验证。其他来源仍按各自报告状态保留 UNKNOWN。目标是保留来源事实并允许未知值，不把不同产品的 credits、tokens、账单金额揉成一个统计口径。

规范化结果在研究原型中沿用 `maef_usage_event.v1` 的事件类型和累计快照语义，并在事件中使用可选 source/provenance envelope。现有 v1 解析器仍严格校验字段，新增可选字段在本 PR 仅供原型使用；尚未批准为稳定 API。不得丢弃源事件，也不得以缺失字段补零。

## 规范化事件

```json
{
  "contract": "maef_multi_env_usage.v1",
  "schema": "maef_usage_event.v1",
  "kind": "response_usage | cumulative_usage | credit_transaction | quota_snapshot",
  "source_type": "codex_cli_rollout | codex_exec_json | codex_cloud_agents_api | chatgpt_usage_export | unknown",
  "source_id": "source-stable-id",
  "provider": "codex-native",
  "session_id": null,
  "thread_id": null,
  "turn_id": null,
  "event_id": null,
  "agent_id": null,
  "parent_agent_id": null,
  "model_id": null,
  "timestamp": null,
  "usage": {
    "input_tokens": null,
    "cached_input_tokens": null,
    "cache_write_input_tokens": null,
    "output_tokens": null,
    "reasoning_output_tokens": null,
    "total_tokens": null
  },
  "cost": null,
  "cost_unit": null,
  "cost_source": "actual_settlement | product_estimate | rate_estimate | unknown",
  "completeness": "complete | partial | unknown",
  "evidence_reference": {"source_file_id": "opaque-id", "line": null},
  "field_provenance": {
    "model_id": {"status": "native_observed | derived | unknown", "source_field": null}
  }
}
```

## 字段约束

- `source_type` 描述明确的源协议/数据产品；`source_id` 标识一次采集流或导出文件。它们不是认证信息，也不能是含凭据的 URL。
- `session_id`、`thread_id`、`turn_id`、`event_id` 仅从来源原字段映射。`event_id` 可映射 response ID；不能用事件行号冒充稳定 ID。若来源没有 Turn ID，则 null，允许另存采集序号，但须标为 derived。
- `agent_id` 表示产生该 usage 的 Agent。`parent_agent_id` 只接受来源明确关系。缺关系时 null；不能依据回复内容或命名习惯推断。
- `model_id` 必须来源于 usage/响应事件本身或被来源明确绑定到该 usage 的元数据。请求设置、默认模型、UI 当前选择不等价于实际响应归因。
- Token 字段必须是来源报告的非负整数或 null。`cached_input_tokens` 是 input 的子集；不能与 input 相加。`total_tokens` 只收录来源显式值，不自行合成。
- `cost` 需要和 `cost_source` 配套。`actual_settlement` 仅用于结算/发票/正式账单记录；Product/Credits 页面显示的预估金额用 `product_estimate`；按公开 rate-card 换算用 `rate_estimate`。Credits 不转换为 USD 或 Tokens。
- `completeness` 是事件覆盖状态：只有来源明确覆盖 Session 全周期且正常结束、所有相关 Agent 已纳入，才标 complete；数据缺行/只有部分 turn/有未解决子 Agent 时为 partial；起点或覆盖无法证明时为 unknown。
- 每个字段均要有 `field_provenance`。native observed 保存原字段路径；derived 保存确定性算法与输入证据；unknown 记录缺失原因。不得只给整体可信度而省略模型/成本等关键字段的来源。
- `evidence_reference` 使用不暴露绝对个人路径的稳定源标识与行号/事件 ID；原始文件由采集者单独保护并计算 SHA-256。

## 去重、累计与断点恢复

1. 单条 response usage 以 `(source_type, source_id, session_id, event_id)` 唯一；同 ID 同内容重复仅保留一次，冲突内容标记完整性冲突并使受影响汇总 UNKNOWN。
2. 累计快照按 `(source_id, session_id, agent_id, model_id, counter_id)` 分流，先按来源顺序号/时间排序。完全相同的 `snapshot_id` 去重；不可比较的顺序或快照回退不得自动归零。
3. 首快照不是起点证明。只有来源能证明从零开始，或采集器从新建 Session 起捕获全部事件时，才能得完整 Session 总量；否则报告末次观测累计值为 observed，完整 Session 值为 unknown。
4. 恢复采集保存上次处理的稳定事件 ID 或快照 ID，并原子更新游标；下次重叠读取按 ID 去重。无稳定源 ID 的文件流用内容哈希+文件内位置定位，并在文件改变/截断时重扫或置 UNKNOWN。
5. 父子 Agent 默认分开保存。只有源协议明确说明父 usage 不含子、且每个子记录全量可见时，才可相加；父事件声明 includes-child 时排除重复子记录；包含关系未知则全体 Agent 合计 UNKNOWN，但可呈报各自 observed 小计。

## 与现有 MAEF v1 的映射与缺口

现有 `usage.py` 已支持 `response_usage`、`cumulative_usage`、`activity_observation`、Credits 交易、估算和来源冲突；也含 `session_id/thread_id/turn_id/agent_id/model_id`、snapshot 去重/差分以及 parent-child 含量冲突处理。本契约将复用这些语义。

`maef_usage_event.v1` 当前还没有 `source_type`、`source_id`、`parent_agent_id`、通用 `cost/cost_source`、`completeness` 和 `evidence_reference` 字段。实现阶段须用有版本的 source envelope/metadata 承载它们，或提出向后兼容的 schema 迁移；不应把未定义字段静默丢弃，也不应为了容纳字段放宽现有严格校验。

## 每源当前承诺

- Codex CLI rollout：本机 CLI 0.179.0 的三个 allowlist rollout 共实测 12 个 `token_usage_record`，原生模型/Turn/response ID/线程快照可读；逐 response 求和与各自末次线程快照一致。完整 Session 起点 UNKNOWN，父子计量可加性 UNKNOWN。原始对话保留本机，仓库仅提交脱敏投影和源 SHA-256。
- Codex `exec --json`：有累计 usage 与 thread UUID；没有 model/turn ID；仅 stdout 流。
- ChatGPT/Codex Usage 页面：依账户/工作区功能提供产品、模型、chat 粒度 Tokens/Credits/估算费用；当前无可用的 MAEF connector/API 会话，自动可读能力未实测。
- Agents API：独立的托管 Agents API 支持通过正式 trace/observability 接口读取 Session/Turn/Agent usage；只适用于由该 API 创建的 sessions，不可冒充 ChatGPT Codex Cloud/ Desktop sessions。
- Codex Cloud：CLI 最小任务与按 thread ID resume 均实测，但其 usage 返回全零且本地无 rollout；真实 Cloud 用量数据源保持 UNKNOWN。
