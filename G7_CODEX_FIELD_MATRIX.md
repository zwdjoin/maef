# G7 Codex 原生字段矩阵

测试对象：本机 `codex-cli 0.179.0` 的 `codex exec --json`，2026-12-19；所有任务均只读，测试数据在 `.g7-p0-project/sample.txt`。原始流仅采集本任务新建的 Session，见 `G7_CODEX_RAW_EVIDENCE/`。

| 字段/能力 | A 单轮 | B 三轮及恢复 | D 父子 Agent | 结论 |
|---|---|---|---|---|
| Session/Thread ID | `thread.started.thread_id` | 三个进程输出同一个 UUID | 父 UUID 和协作接收 thread UUID 可见 | CLI 可得；子 Session 关联只部分可观测 |
| Turn ID | 无 | 无；按独立进程/事件顺序区分 | 无 | UNKNOWN；不能按稳定 Turn ID 归并 |
| Model ID | 无 | 无 | 父、子均无 usage 记录中的模型字段 | UNKNOWN；配置请求值不能替代实际模型归因 |
| `input_tokens` | 29108 | 累计快照 29105 → 58454 → 88057 | 父累计 65125 | 可得；恢复输出为线程累计计数器 |
| `cached_input_tokens` | 19751 | 累计快照 14500 → 43721 → 73187 | 父累计 59899 | 可得；为输入的子集，不应再加到 input 上 |
| `cache_write_input_tokens` | 0 | 0 → 0 → 0 | 父为 0 | 可得；本样本为零 |
| `output_tokens` | 74 | 累计快照 80 → 160 → 248 | 父累计 120 | 可得 |
| `reasoning_output_tokens` | 0 | 0 → 0 → 0 | 父为 0 | 可得；本样本为零 |
| `total_tokens` | 未提供 | 未提供 | 未提供 | UNKNOWN；不自行假定输入/输出口径并合成字段 |
| 实际费用 | 未提供 | 未提供 | 未提供 | CLI 流不可得；其他计费渠道未测，UNKNOWN |
| Session 起点/完整性 | 测试明确创建新 ephemeral Session，单次 Turn 完成 | 新建 Session 后完整捕获 3 次完成事件，随后跨进程 resume | 仅父输出可见 | B 的受控样本可从首快照建立测试起点；任意导入的中途日志不能证明起点 |
| 父子 token 覆盖/去重 | 不适用 | 不适用 | 父 JSONL 有 spawn/receiver UUID，无子 usage 事件 | PARTIAL/UNKNOWN；不可从父输出推断子 usage 或包含关系 |
| 墙钟时间 | JSONL 无可用 start/end 时间对 | 同左 | 同左 | UNKNOWN；外部命令耗时受传输重试影响，不视作模型耗时 |

## B 的独立差分复算

Codex CLI 维护者在公开仓库说明 `turn.completed.usage` 是累计 Thread totals，恢复后的输出包含先前 Turn。故只对同一 Thread 相邻累计快照求差：

| Turn | input 增量 | cached input 增量 | cache-write 增量 | output 增量 | reasoning 增量 |
|---|---:|---:|---:|---:|---:|
| 1 | 29105 | 14500 | 0 | 80 | 0 |
| 2 | 29349 | 29221 | 0 | 80 | 0 |
| 3 | 29603 | 29466 | 0 | 88 | 0 |
| 合计/最终累计 | 88057 | 73187 | 0 | 248 | 0 |

逐字段验证 `sum(deltas) == final cumulative snapshot` 均为 true。计算过程由 `G7_CODEX_RAW_EVIDENCE/recalculate.py` 对原始 JSONL 确定性复算，结果保存于 `independent-recalculation.json`。缓存输入是 input 子集，不能与 input 相加。首快照仅因本测试显式从新 Session 启动才被视作本样本基线；离线日志若缺少开头，完整 Session 值必须 UNKNOWN。

## 与现有 MAEF 解析器的接口差异

现有 `src/maef/usage_codex.py` 接受本地 rollout 格式 `session_meta` + `event_msg/token_count/info.total_token_usage`，并限定 CLI rollout 版本 `0.178.0-alpha.5`。本次当前 CLI 的 `--json` 流使用 `thread.started`、`turn.completed.usage`、`collab_tool_call` 等 schema，版本也没有写入流。该解析器不能直接解析本次取得的 `--json` 流。此处只记录兼容性发现，不修改 G7 代码。

## 公开依据

- [OpenAI Codex 仓库 Issue #33189 的维护者答复](https://github.com/openai/codex/issues/33189)：说明 `turn.completed.usage` 的 Token 字段及恢复后的累计 Thread total；并说明 Responses endpoint 不提供 Dollar cost estimates。该 Issue 属于公开仓库讨论，不应被误称为正式稳定 API 契约。

## 本轮本机 rollout 0.179.0 证据补充（2026-12-19）

本节只描述本轮任务 Session 的本地 rollout，不改变上文对 `codex exec --json` stdout 的字段观察。CLI `--json` 的 Model/Turn 缺失不能推广到 rollout 数据源。

| 字段/能力 | 本轮 rollout 观察 | 当前可得性 |
|---|---|---|
| session/thread ID | `token_usage_record` 提供 `session_id`、`thread_id` | 原生可得 |
| Turn/root Turn | 每记录提供 `turn_id`、`root_turn_id` | 原生可得 |
| Response/event ID | 每记录提供稳定 `response_id` | 原生可得，可用于去重 |
| Model | 记录绑定 `model`，三样本为 `gpt-6-luna` | 样本原生可得 |
| Input/cache/write/output/reasoning/total | usage 和 `thread_token_usage` 均含六字段 | 本样本原生可得 |
| 完整 Session 起点 | 文件本身不提供日志完整性证明 | UNKNOWN |
| Parent Agent ID | 子 `session_meta.source.subagent.thread_spawn.parent_thread_id` | 本 D 样本原生可得 |
| Parent/child 可加性 | 没有正式包含语义 | UNKNOWN；联合汇总禁止给精确值 |
| Cost/settlement | 无成本字段 | UNKNOWN |

B 共 6 个 response/3 turns，D 父 4、子 2 个 response。独立复算分别得到 B input/cached/output/total `88057/73187/248/88305`，D 父 `65125/59899/120/65245`，D 子 `32239/16010/81/32320`，均与各自末次 thread snapshot 完全一致。源 SHA 和脱敏 evidence 在 `G7_CODEX_RAW_EVIDENCE/`。

本地 rollout 原始文件没有加入 Git；原先表格中“CLI stdout 中缺模型/Turn”仍然成立，只适用于上文 `--json` 流。
