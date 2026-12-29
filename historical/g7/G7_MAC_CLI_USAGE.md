# G7 Mac Codex CLI 用量采集验证

> 历史验证记录，绑定 PR #124 的 2026-12-19 样本和当时实现。v0.5 自动发现与当前支持边界见 [G7 v0.5 验收矩阵](../../docs/verification/G7_V05_ACCEPTANCE.md)。

状态：`PARTIAL`。本报告只覆盖本轮 Mac 本机 Codex CLI 0.179.0 的显式测试会话，不代表其他 CLI 版本或 Desktop/Cloud。

## 可观测来源

本轮保留的 `codex exec --json` 证据仍显示 `turn.completed.usage` 的累计线程快照及 Thread ID；该流未提供可用的实际模型和稳定 Turn ID。相同任务在 CLI 创建的本地 rollout 中另有 `token_usage_record`，可直接观察 `session_id`、`thread_id`、`turn_id`、`root_turn_id`、`response_id`、`model`、逐响应 `usage` 和 `thread_token_usage`。因此，旧的“CLI 缺少模型、Turn 及子 Agent usage”结论仅适用于 `--json` stdout 流，不能推广到本地 rollout。

本机 TUI 交互流程本轮未单独测试，状态 `UNKNOWN`。`exec --json` 和本地 rollout 不是 TUI 实测的替代证据。

## 真实样本和复算

使用本轮 B 三轮会话和 D 父/子 Agent 测试生成的三个精确 Session ID。采集程序仅在 Codex sessions 目录中解析这些 ID，不枚举其他 Session。原 rollout 仅保留在本机；仓库提交 allowlist 脱敏投影、原文件 SHA-256、文件内行号及复算脚本，不提交原始对话内容或绝对路径。

| 样本 | Response 记录 | Turn 数 | 模型 | Input | Cached input | Output | Total | 与末次线程快照复算 |
|---|---:|---:|---|---:|---:|---:|---:|---|
| B 多轮 | 6 | 3 | `gpt-6-luna` | 88,057 | 73,187 | 248 | 88,305 | 完全相等 |
| D 父 Agent | 4 | 1 | `gpt-6-luna` | 65,125 | 59,899 | 120 | 65,245 | 完全相等 |
| D 子 Agent | 2 | 1 | `gpt-6-luna` | 32,239 | 16,010 | 81 | 32,320 | 完全相等 |

三个样本的 `cache_write_input_tokens` 和 `reasoning_output_tokens` 为 0，且原生事件提供 `total_tokens`。缓存输入属于 input 子集，不应重复相加。上表表示选定 rollout 中的观测记录；任意 rollout 是否从 Session 起点无损保留仍不能普遍证明，所以完整 Session 覆盖状态仍为 `UNKNOWN`。

B 的 6 条 response 记录分属 3 个 native `turn_id`。逐响应 usage 求和与最后 `thread_token_usage` 逐字段相等。D 父子有独立 thread UUID、response ID 和 token 记录；子 rollout `session_meta` 显式记录 parent thread UUID，父事件也有 agent receiver ID。模型、Turn、父子链接在本样本可观测。但 Codex 未在本机 schema 文档中明确声明父 usage 与子 usage 的可加性，因此合并报告会将父子共同 root turn 的总量标记 `UNKNOWN`，只显示各自单独统计。没有基于样本相等性推断计费互斥。

## 适配器行为

本轮原型支持明确版本 `0.179.0` 的 rollout `token_usage_record`，按稳定 `response_id` 去重，并读取同一条记录的原生模型、Turn、线程累计字段。相同文件里的旧 `event_msg/token_count` 与 response 事件重叠，所以 `0.179.0` 路径忽略这些累计快照，避免把快照和增量相加。独立复算脚本另将 response sum 与每线程末次累计快照核对。旧版 `0.178.0-alpha.5` 累计-only 路径仍保留“首快照不是 Session 起点证明”的 UNKNOWN 保护。

`discover_sessions()` 只接受调用者提供的 Session ID，并在 sessions 目录中精确解析；当前不做无人值守的全目录扫描。发现流程拒绝零 ID、重复 ID、歧义路径及不安全符号链接输入。

## 限制

- TUI 独立交互场景：`UNKNOWN`，未测试。
- 非正常强制中断、日志截断后恢复：`UNKNOWN`；稳定 response ID 有助去重，但本轮未验证截断文件的自动恢复。
- 完整任意 Session 起点/覆盖：`UNKNOWN`。
- 父子 usage 可加性：`UNKNOWN`，所以组合总量 UNKNOWN。
- CLI 原生费用、真实账单费用：`UNKNOWN`；没有费用事件。
- 只实测 `0.179.0` rollout；其他 schema 版本不得假定兼容。

证据及文件级 SHA-256 见 `G7_CODEX_RAW_EVIDENCE/codex-rollout-evidence-manifest.json`、`codex-rollout-token-projection.jsonl` 和 `native-rollout-independent-recalculation.json`。历史 `codex exec --json` 三轮差分实验未重跑。
