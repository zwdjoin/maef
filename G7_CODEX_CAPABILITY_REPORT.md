# MAEF G7-P0：Codex 原生 Token 数据可获取性实测

## 执行摘要

本机 `codex-cli 0.179.0` 在 `codex exec --json` 的 `turn.completed.usage` 中提供输入、缓存输入、缓存写入、输出及推理输出 Token 字段。事件同时提供 Thread UUID。新 Session 执行一轮、同一 Session 执行三轮并跨进程恢复，以及一次主 Agent 委派单一子 Agent 的真实测试均已执行。

三轮样本输出累计 usage，而不是相互独立的每轮 usage：输入从 29105 增至 58454、88057，输出从 80 增至 160、248。按相邻累计快照差分，三轮输入增量分别为 29105、29349、29603，输出分别为 80、80、88；差分合计与最终累计一致。OpenAI Codex 仓库维护者也明确说明恢复后 `turn.completed.usage` 是累计 Thread totals。若把累计快照直接相加会重复计算。

本接口不能提供实际 Model ID、独立总 Token 字段或实际费用。父流显示子 Agent 协作调用及 receiver thread UUID，但不包含子 Agent Token usage。Desktop 测试因 Computer Use 宿主拒绝访问应用而未执行，状态 UNKNOWN。当前 MAEF 原生 rollout parser 所接受的事件 schema 与本次 `--json` schema 不同。

**结论：Codex CLI 足以支持有明确采集边界的本地累计 Token 统计；不足以单独支撑全平台、完整模型/Agent 归因及真实费用统计。推荐分层统计，费用分离，Desktop 和缺失归因保持 UNKNOWN。**

## 范围与环境

- 仓库：`/Users/zwd/work/project/maef-0.4/maef`
- 隔离 worktree：`.worktrees/g7-p0-codex-data`
- 分支：`research/g7-p0-codex-data`
- 建立基线：检查时 `origin/main` `3f6c925687261d42fc063b763089b8faad0a18fd`
- Codex CLI：`codex-cli 0.179.0`
- 测试项目：`G7_CODEX_RAW_EVIDENCE/test-input.txt`，仅三行非敏感测试文本
- MAEF main/G7 正式代码、正式 Skill/Plugin、用户配置和消费项目均未修改
- 未读取、复制认证凭据；只保存本次生成的 CLI JSONL 和 stderr

## 测试过程与观察

### A：CLI 新 Session 单轮

调用：`codex exec --json --ephemeral --no-subagents --skip-git-repo-check --cd .g7-p0-project --sandbox read-only ...`，读取三行样例文件并返回行数。事件顺序为 `thread.started`、`turn.started`、工具调用/结果、`agent_message`、`turn.completed`。返回值为 3；Thread ID 为 `01a28c32-bcb9-7863-bd77-77beccef0e65`。

真实 usage：input 29108，cached input 19751，cache-write 0，output 74，reasoning output 0。事件无 `model_id`、`turn_id`、`total_tokens`、费用。JSONL 同时记录 WebSocket 请求超时及 HTTPS fallback 告警，任务最终正常完成。

### B：同一 Session 三个独立任务

先创建非 ephemeral CLI Session，随后分别执行词数检查和第二行首字符检查。第二、三轮均使用 `codex exec resume <Thread UUID>`，是独立 CLI 进程恢复同一 Session。三个命令均产生一条 `turn.completed`，Thread ID 始终为 `01a28c37-b663-70c2-999e-8236085ee3d3`，结果依次为 3、3、`b`。

原始累计快照和差分见 [字段矩阵](G7_CODEX_FIELD_MATRIX.md) 与 [独立复算结果](G7_CODEX_RAW_EVIDENCE/independent-recalculation.json)。三项累计字段（input/cache/output）按 turn 增长，且最终累计等于逐轮差分和。此样本确认正常结束后 resume 保持 Thread identity 和累计值；没有测试强制终止/损坏 Session 文件等异常恢复路径。

### C：中断与恢复

B 同时作为正常结束与跨进程恢复样本：第一条 `exec` 完成后进程退出，再通过 `resume` 在原 Session 执行两条任务。对该受控样本首快照作为零基线，差分覆盖三个完成 Turn；未重复计入。事件本身没有明确 Turn ID 或 Session 起点标志；若未来只能拿到中途快照或恢复后的局部日志，完整 Session 总量应为 UNKNOWN。

### D：父子 Agent

单次任务要求父 Agent 只委派一个只读子 Agent 统计测试文件行数。父 Session `01a28c3b-f835-7623-a526-baeacf4e89ce` 产生一个 `collab_tool_call`/`spawn_agent` 事件，暴露 receiver thread UUID `01a28c3c-4d78-7312-aa7d-4718d3be3e26`；父最终回答子结果为 3。父流中未见子 Agent 的 `turn.completed.usage`、Model ID 或子 Session 独立 usage。父累计 usage 为 input 65125、cached input 59899、cache-write 0、output 120、reasoning output 0。

由于只收集父命令 stdout 的结构化事件，没有取得子 Agent 自身的 usage 流，无法判断父计数是否含子请求、子请求是否另计，以及父子数据如何去重。结果为 PARTIAL，不能产生精确父/子/模型成本归因。

### E：Desktop 交互 Session

Computer Use 的 app inventory 显示 Codex/ChatGPT app `com.openai.codex` 正在运行。随后 `cua.getApp("com.openai.codex")` 返回宿主策略错误：“Computer Use is not allowed to use the app … for safety reasons.” 因此没有检查 Desktop UI、执行 Desktop prompt 或访问其会话数据。未尝试读取 Desktop 本地数据库/日志，也未用嵌套 CLI 模拟 Desktop。此项 UNKNOWN，缺少当前宿主允许访问的 UI 或官方数据导出/接口证据。

### F：费用

所有实测 JSONL 中均不存在 cost/amount/currency 字段。公开 Codex 仓库维护者表示 Responses endpoint 不提供 Dollar cost estimates，见 [Codex Issue #33189](https://github.com/openai/codex/issues/33189)。该证据说明不能从该接口取得金额，不能证明账户订阅费用或其他账单系统没有费用数据。本次未访问账单页面或账户数据。

## 可复算性、差异与可信度

独立 Python 脚本只读取五个原始 JSONL 文件，提取 Thread ID 与累计 usage，复算相邻差分和末次快照一致性。结果：B 的五项 usage 差分和均等于最终累计快照；事件中 Model ID、费用字段均缺失。脚本及结果在 `G7_CODEX_RAW_EVIDENCE/recalculate.py`、`independent-recalculation.json`。

注意：`cached_input_tokens` 是 input 的子集，不与 input 相加。原生流未提供 `total_tokens`，本报告不自行定义或补造总 Token。会话活动按 raw JSONL 命令分片与顺序识别，没有事件级 Turn ID。若调用中断且未形成 `turn.completed`，本次没有验证 incomplete response 的 usage 是否包含在随后累计数据中。

## 结果表

| 能力 | 结果 | 可信度说明 |
|---|---|---|
| CLI 单轮 Token | PASS | fresh ephemeral Session 的一条真实完成事件，字段可复核 |
| CLI 多轮累计 | PASS（受控 Session） | 三轮累计快照 + 恢复差分，末值与增量和一致 |
| Session 恢复 | PASS（正常恢复路径） | CLI 进程退出后按 UUID resume，Session ID 连续；异常中断路径未测 |
| 父子 Agent 归因 | PARTIAL | 父侧 spawn/receiver 可见，子 usage 与 Model ID 缺失 |
| Desktop 用量 | UNKNOWN | Computer Use app 访问被宿主安全策略拒绝，未有数据源证据 |
| Model 归因 | UNKNOWN | 本次 CLI 事件中无实际模型身份字段 |
| 真实费用 | UNKNOWN | CLI JSONL 无费用字段；其他账单渠道未查 |

更细字段状态见 [G7_CODEX_FIELD_MATRIX.md](G7_CODEX_FIELD_MATRIX.md)；执行建议见 [G7_CODEX_RECOMMENDATION.md](G7_CODEX_RECOMMENDATION.md)。

## MAEF 现有 G7 工具兼容性

只读检查表明当前 `src/maef/usage_codex.py` 读取 rollout 文件中的 `session_meta`、`event_msg` 类型 `token_count` 和 `info.total_token_usage`；并将首累计快照标记成 Session 起点 UNKNOWN。这一谨慎策略与当前数据特性一致。但本次当前 CLI `--json` 输出不符合该输入 schema，且当前版本 0.179.0 不见于现有支持版本。现有适配器对另一个 rollout schema 的测试，不代表它已能读取当前 CLI `--json` 事件。

该不兼容是尚待授权开发的适配器缺口；本任务没有修改 MAEF G7 正式实现，也没有运行 MAEF 测试套件。

## 复现命令与原始证据

原始证据文件：

- `cli-A-raw.jsonl`、`cli-A-stderr.txt`、`cli-A-final.txt`
- `cli-B-turn1.jsonl` 至 `cli-B-turn3.jsonl` 及相应 stderr
- `cli-D-parent.jsonl`、`cli-D-stderr.txt`
- `independent-recalculation.json`、`recalculate.py`

采样使用只读 sandbox 和限定的测试项目，所有命令原始输出已保留。独立复算命令：`python3 G7_CODEX_RAW_EVIDENCE/recalculate.py`。采集期间 CLI 有 TLS 证书名称不匹配警告及回退，但命令完成；原始警告未删除。原始 evidence 仅包含本任务生成会话，不包含用户原有 Session 数据。

## 尚缺证据

- Desktop 原生会话数据可见性及其 Token/schema（宿主访问阻断，UNKNOWN）。
- 精确有效模型 ID、父子 Agent 子端 usage 和明确包含关系（CLI 输出未提供，UNKNOWN/PARTIAL）。
- 账户级实际费用数据（本任务不访问，UNKNOWN）。
- CLI 非正常中断、缺失中间 JSONL 片段的完整性及恢复防重复保证（未测，UNKNOWN）。
- 当前 `--json` schema 版本标识和 MAEF 当前解析器的适配测试（未实施）。

## 多环境扩展与本机 rollout 复验补充（2026-12-19）

此补充绑定 PR #124 增量原型代码和本轮明确选择的三份 Mac 本机 Codex CLI 0.179.0 rollout。原始 rollout 不提交仓库；allowlist 清单、源文件 SHA-256、脱敏 token-record 投影和复算见 `G7_CODEX_RAW_EVIDENCE/codex-rollout-evidence-manifest.json`、`codex-rollout-token-projection.jsonl` 与 `native-rollout-independent-recalculation.json`。历史 `codex exec --json` 三轮实验未重跑，上一节结论仍仅描述那个 stdout schema。

新读到的 rollout 包含 12 个 `token_usage_record`：B 三轮 6 条、D 父 4 条、D 子 2 条。该记录提供 `session_id/thread_id/turn_id/root_turn_id/response_id/model/usage/thread_token_usage`。独立复算逐字段确认各线程 response usage sum 与其最后线程累计快照相等，且快照单调。当前 adapter 使用 response rows 计量、用线程快照交叉核对；同一 0.179.0 rollout 内旧 `event_msg/token_count` 是重叠累计视图，明确不再叠加进报告，避免重复计数。

D 父子关系由 child session metadata 中 parent thread id 和父事件的 receiver thread ID 明确连接；子记录自身具有独立 thread、response、turn、model 和 usage。由于没有获得 Codex 对父子 usage 互斥/包含语义的正式保证，单独的父、子线程 observed totals 可报告，联合父子总量必须 UNKNOWN。每个 Session 的来源覆盖完整性仍 UNKNOWN；文件内 response sum 与快照相等不能证明日志没有缺失。

Cloud 新增一轮极简 Cloud `exec --json` 和一次同 thread resume：thread ID 可恢复，但两次 usage 都为全零且本地没有对应 rollout，真实 usage 保持 UNKNOWN。Codex Desktop 原生用量仍因当前宿主拒绝 app 访问且没有可用 connector 而 UNKNOWN。ChatGPT Usage 官方界面/企业聚合 API 有产品层指标说明，但当前未获得账号/API 读取授权，不声称自动采集通过。详情见 `G7_MAC_CLI_USAGE.md`、`G7_CLOUD_USAGE.md`、`G7_DESKTOP_USAGE.md`、`G7_CHATGPT_USAGE.md` 与 `G7_MULTI_ENV_COMPARISON.md`。

**原型测试结果：** Python 3.11.17 下 `tests.test_usage`, `tests.test_usage_codex`, `tests.test_benchmark_usage` 共 88 passed。测试发现并修复 response 与累计快照重叠计入风险，并验证父子合并在 inclusion 未知时产生 UNKNOWN。此结果不是 PR CI 结果；Python 3.12/3.13 和 Docs CI 待最终 Head。

**代码/复评绑定：** adapter 与回归测试最终代码提交 `c75d998b5078e31aaf7a9e7bf83d66a83fb6b7ef`，包含实现提交 `0ac73f6` 及 Session ID 匹配加固。独立 Reviewer 复核了该隔离 worktree 的 0.179.0 计量冲突处理、父子 UNKNOWN 和 symlink discovery，无阻断；子 Agent inclusion UNKNOWN 等产品能力边界仍保留。评审以该代码提交及其父子汇总安全修复 diff 为对象；随后仅文档/证据继续更新。

**运行时同步清单复验：** 本原型触及 `src/maef/usage.py` 与 `src/maef/usage_codex.py`，MAEF Skill 的 `sync.json` 同时绑定 framework runtime 文件摘要，因此按 `scripts/verify_skill_sync.py --refresh` 刷新 runtime digest 与 review note；canonical Skill 正文和 references 未修改。原始 GitHub Python CI 因旧摘要有 1 项插件打包测试失败，其他已完成测试 466 passed/77 subtests；Docs CI 成功。刷新提交 `a458910ed7fee8493b6700a637cf54ec90e1990c` 后，本机 verify_skill_sync PASS、skill sync/plugin/usage 118 passed，完整 `pytest -q tests` 467 passed/77 subtests passed。最新 PR Head 的 GitHub CI 待重跑。
