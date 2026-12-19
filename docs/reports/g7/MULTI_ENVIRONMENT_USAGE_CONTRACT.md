# G7 多环境用量数据契约（Draft v1）

本契约是来源中立的规范化目标；它不声称任一 Codex 环境已经提供所有字段。原始来源只读保留，解析结果必须能回指来源事件和内容摘要。未知、缺失、不可访问和冲突均不得转为零。

## 记录结构

每条规范化记录至少包含：

| 字段 | 类型 / 缺失语义 |
|---|---|
| `schema` | 固定 `maef_usage_observation.v1` |
| `source_type` / `source_id` | 来源类别和来源实例；标识符按隐私策略匿名化 |
| `session_id` / `turn_id` / `event_id` | string 或 `null`；不得从时间/顺序臆造稳定 ID |
| `parent_agent_id` / `agent_id` | string 或 `null`；关系需有来源证据 |
| `model_id` | string 或 `null`；实际响应模型，不能用配置值替代 |
| `timestamp` | 时区明确的时间或 `null` |
| Token 字段 | 非负整数或 `null`：input、cached input、cache write input、output、reasoning output |
| `cost` / `cost_source` | 精确十进制字符串及币种/来源类别，或 `null`；估算与实际结算分开 |
| `completeness` | `COMPLETE`、`PARTIAL`、`UNKNOWN` |
| `evidence_reference` | 原始文件/事件标识、SHA-256、记录索引或官方引用 |
| `field_evidence` | 每字段含 `value`、`status`（`OBSERVED`/`DERIVED`/`UNKNOWN`/`CONFLICT`）、`source`、`confidence` |

数值 `0` 仅在原始数据明确给出零时有效。缓存输入与推理输出是各自父项的子集，不重复加总。累计快照必须在来源适配层标记 `CUMULATIVE`，增量标记 `DELTA`；累计差分要求同一计数范围、顺序完整、期间无未解释下降，并保留首快照为基线的事实。没有可靠起点时，完整 Session 总量 `UNKNOWN`。

事件去重键优先使用来源命名空间中的 `event_id`；无稳定事件 ID 时不得仅按相同数值去重。冲突事件使受影响范围 `UNKNOWN`。父子总量只有来源明确声明包含关系且子端覆盖可核实时才能避免双计；否则分别报告，汇总完整性为 `PARTIAL` 或 `UNKNOWN`。

## 来源可观察性及保护

适配器只能读取用户明确授权且可访问的来源。默认禁止递归扫描会话目录；必须由用户提供路径或经项目明示允许的标准发现位置。拒绝符号链接/路径逃逸，限制文件、行、总字节和事件数量；不解析或输出提示词、会话正文、凭据、认证数据库或无关配置。官方受支持接口优先于私有格式；格式/版本不识别时拒绝并报告 `UNKNOWN`。

兼容性探针只记录版本、schema、字段存在性和脱敏计数，不复制其他用户会话。原始证据保持只读、SHA-256 固定；脚本输出不得改写原始文件。

## 当前项目映射

现有 `maef_usage_event.v1` / `usage.py` 已提供响应/累计事件、事件 ID 冲突、累计快照差分和完整性未知逻辑。当前本地 rollout `usage_codex.py` 仅验证过 `0.178.0-alpha.5` 的 `session_meta` + `event_msg.token_count` 格式，且明确要求单 Session、首快照非完整起点。PR #124 留存的 CLI `codex exec --json` 0.179.0 JSONL 是另一 schema，不能由现有 rollout 适配器读取。规范契约至产品事件模型的映射、原始 CLI JSONL 适配和持久化自动发现均为待验证项。
