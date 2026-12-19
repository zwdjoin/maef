# MAEF 离线用量与效率报告

`maef usage report` 支持两种显式运行方式：`--source` 对用户指定的结构化 JSONL 文件做离线统计；`--auto-codex` 按需从本地 Codex Session 索引发现并读取匹配的 rollout。两种方式都不启动模型、不联网、不运行后台服务、不写数据库。除明确验证的 Codex 版本/格式外，原生输入一律拒绝或标为未知。

## 运行

```sh
maef usage report --source ./usage.jsonl
maef usage report --source ./usage.jsonl --links ./activities.json \
  --rates ./rates.json --group-by role,model,model_version,reasoning_effort,speed,session_id \
  --format json
```

可重复传入 `--source`。`--from` 和 `--until` 接受带时区的 ISO-8601 时间，窗口左闭右开。CLI 默认输出终端摘要；JSON 输出包含同一统计结果、来源范围、费用、覆盖和未知原因。错误返回 2，不会阻塞其他研发工作。

## Token 事件

`--source-format codex-native` 只支持文档列出的本地 Codex rollout 版本并要求显式选定单一 Session。原生日志首个累计快照仅作差分基线，不能证明它等于 Session 起点；因此该适配对完整 Session Token 总量、费用及派生用量报告标记 UNKNOWN。后续可计算差分仅用于诊断，不作为完整 Session 总量。父子 Session 覆盖范围同样未知。不要用此适配推断完整研发成本。

每行一个 JSON 对象。响应增量例子（数值为合成样例，不是宿主遥测或价格）：

```json
{"schema":"maef_usage_event.v1","kind":"response_usage","provider":"codex","response_id":"resp-1","timestamp":"2026-12-01T00:00:00Z","session_id":"session-1","thread_id":"thread-1","turn_id":"turn-1","agent_id":"agent-1","role":"Luna","model_id":"model-x","model_version":"model-x-2026-11","reasoning_effort":"high","speed":"standard","service_tier":"priority","usage":{"input_tokens":120,"cached_input_tokens":40,"cache_write_input_tokens":0,"output_tokens":50,"reasoning_output_tokens":15,"total_tokens":170}}
```

`response_id` 在 provider 命名空间内用于去重；同一 ID 的时间、Session、Agent、角色、模型、版本、模式或 Token 用量任一冲突时，该 ID 不参与统计，受影响的整体 Token 总量为 unknown。累计差分按显式单调序号处理；序号/时间冲突、未标记下降、错误子集差分或采样跨过请求窗口边界时，不报告精确残量。差分跨越 model-version、role、reasoning、speed 或任务/阶段等归因标签变化时，Token 总数仍按可证差值保留，跨越区间的对应分组归因为 `unknown`，不把变化后的版本当作整个区间归属。父累计声明包含子用量时，仅在父/子同一可靠 root 范围且父各 Token 类不小于子视图时保留父总、丢弃子视图并把父模型/角色归因标为 unknown；父的 root/turn 与同 Session/thread 无 root peer 不一致、父小于子、父子关系缺失、跨 Session 重复 root ID 或同域存在多个未证明互斥的累计 counter 时相关总量为 unknown，不把两边相加。输入含缓存读时，普通输入是 `input_tokens - cached_input_tokens`；推理输出是输出子集，不重复相加。写缓存是否独立计价需事件明确给出 `cache_write_billing`，否则费用为 unknown。

累计计数用 `kind=cumulative_usage`，需包含 `counter_id`、`snapshot_id`、严格递增整数 `sequence`、非递减时间、用量和同一计数范围标识。首值默认只是基线；只有 `starts_at_zero=true` 可计入首值。窗口计算会读取显式文件中的窗口前基线；若差分区间跨过窗口起点，或其它边界、顺序无法确认，则受影响总量 unknown。计数下降必须显式 `reset=true`；无标记下降后暂停该计数域，直到明确重置，且总量标记 unknown。

同一 provider/Session/thread/Agent/model范围在当前窗口同时存在响应与累计层时，只有逐类 Token 向量完全相同才能去重；否则总量 unknown。窗口外响应不抑制窗口内累计值。父 aggregate 与 child 不在同一明示 root 时，或 aggregate 的任何 Token 类小于 child 视图时，不做父子相加或父总采信；多 counter ID 没有互斥类别契约时不相加。功能授权窗口的累计差分若起点早于授权时刻且终点恰在或晚于授权时刻，功能用量 unknown。`--from`/`--until` 若只覆盖功能授权到验收区间的一部分，功能 Token、费用、单位功能对比、返工和活跃时间相关指标均为 unknown；授权到交付墙钟本身仍可依据完整边界显示。缺失字段、冲突或不完整来源保持 unknown/partial，不猜测分摊。

## 费用与配额

费率文件顶层格式为 `{"schema":"maef_rate_snapshot.v1","version":"...","entries":[]}`。初始可为空；本仓库不含猜测价格。每个费率条目需要 `kind`（`estimated_credits` 或 `api_equivalent`）、精确 `provider`、`service_tier`、`model_id`、`model_version`、`reasoning_effort`、`speed`、`region`、`endpoint`、`plan`、币种、HTTPS 来源 URL、生效起日、`unit:"token"`、`quantity_base:1000000` 和各互斥 Token 类别费率。用量事件也必须带齐且逐项匹配上述计费维度；输入/输出计数缺失、任何收费组成无法核对时费用整体为 unknown。缺模型版本、地区、端点、方案、服务层、速度或强度时为 unknown。程序不会联网核价；报告只公开来源域名，快照摘要以规范化内容 SHA-256 标识，来源申报未由本程序抓取或独立核实。

`credit_transaction` 只有带唯一交易 ID 且来源记录为 `settled` 才进入“来源报告已结算 Credits”，冲突交易 ID 排除。`provider_credit_estimate` 作为独立来源范围显示，不覆盖 Token 费率估算；不做来源与 Token 记录的未证范围联结。`quota_snapshot` 要求明确单位，并按配额和窗口显示最近的 `used/limit`，不换算成本。估算 Credits、来源报告已估算 Credits、来源报告已结算 Credits、API 等效 USD 与订阅额度分别统计，不相加、不互相推断。无适用费率、缓存写语义或可证来源时估算为 unknown。

## 任务、功能与活动关联

可选 links 文件格式为 `maef_usage_links.v1`，使用 `response_id`、`turn_id` 或 `session_id` 的精确映射；冲突映射拒绝生成报告。链接注入的 activity/stage/PR/SHA 元数据与事件自身使用同一白名单校验；活动 event_id 冲突时拒绝生成顺序依赖的候选统计。链接按显式索引匹配，不逐链接扫描全部输入事件。区间需要 Agent 身份；相同 Agent 的重复区间先并集，缺区间或缺 Agent 则 Agent 努力时间 unknown。重复活动指纹的 Token 只计算首个动作以后的不同 Response ID。示意：

```json
{"schema":"maef_usage_links.v1","features":[{"feature_id":"F-1","comparison_id":"same-requirement-v1","quality_standard_id":"acceptance-v1","authorized_at":"2026-12-01T00:00:00Z","accepted_at":"2026-12-01T02:00:00Z","acceptance_ref":"EVI-1"}],"links":[{"match":"response_id","key":"resp-1","task_id":"T-1","feature_id":"F-1","activity":"implementation","agent_id":"agent-1","stage":"G7-A","pr_number":"120","commit_sha":"abc123","rework":false,"started_at":"2026-12-01T00:10:00Z","ended_at":"2026-12-01T00:30:00Z"}]}
```

功能统计只纳入已明确授权时间至验收时间（含边界）的关联事件；缺少任一边界、存在影响该统计的 Token 完整性冲突或缺少验收证据时相关结果为 unknown。活动候选按 activity、task、feature 范围分组，并用 response ID 去重。可按 `role`、`model`、`model_version`、`reasoning_effort`、`speed`、`session_id`、`task_id`、`feature_id`、`activity`、`stage`、`pr_number` 和 `commit_sha` 分组。模型对比按相同 `comparison_id`/质量标准展示 Luna、Sol、Astra 的输入样本及单位验收功能 Token/估算 Credits；`three_role_input_present` 只表示三种角色均出现在输入中，不证明实际配对实验、模型身份或盲评质量，需由独立证据确认。

`activity_observation` 只接受事件类别和调用方已脱敏的十六进制指纹。完全相同的输入、结果、环境与状态指纹只生成“重复候选”计数，不判定为浪费；必要评审、测试、恢复和需求变化不可由工具自动认定无效。

可复算的纯合成样本位于 `tests/fixtures/usage/`。运行上面的命令并把 `--source`、`--links`、`--rates` 指向该目录，预期总 Token 为 370，普通输入 210、缓存输入 50、输出 110、推理输出 30，重复响应删除 1 条；Credits、API 等效费用和配额均为 unknown。该样例只验证算术与报告，不代表真实模型行为或价格。

## 隐私、边界与限制

- 单行最多 1 MiB，最多显式指定 128 个源文件，合计读取最多 64 MiB，links/rates JSON 各最多 4 MiB，总事件数与唯一事件存储有上限；超限或畸形输入中止报告，不淘汰旧键伪造精确总量。
- 通过逐级目录句柄和 no-follow 打开，拒绝路径中的任意符号链接和非普通文件，避免末级检查后的路径替换。解析后仅保留字段白名单；拒绝控制字符、本地路径片段和带凭据/query/fragment 的费率 URL；输出中的 Session、task、feature、quota、引用及其他敏感标识使用稳定匿名标签，来源 URL 仅显示域名；不保留日志正文、提示词、源码、命令、路径或错误正文。未知扩展字段被忽略。
- 默认最多 250,000 条事件、100,000 个分组和 128 个源文件，所有源文件合计最多读取 64 MiB；links/rates JSON 各最多 4 MiB。内存随保留的 ID 与分组增长，不承诺恒定内存。
- 数据为空、部分字段缺失、无模型版本、无有效费率、无结算流水、无活动链接都分别显示 unknown；unknown 不是零。
- 总量 unknown 时，JSON/终端仍可给出独立标记的 `known_subtotal`（只含完整、已去重记录）和完整记录覆盖比；任何 Token 冲突会抑制该 subtotal。partial subtotal 不会冒充精确总量。provider 在报告输出中按稳定摘要匿名化，包括配额来源。
- 本功能可离线独立运行；自动采集只读取调用方选择条件匹配的本地 Codex rollout，不读取提示词正文、凭据或无关配置。完整 Session 覆盖、宿主原生模型生命周期归属、真实结算/配额和官方费率适用性仍未证明。

### 本地 Codex 原生 JSONL（按需发现与适配）

```sh
maef usage report --auto-codex --project . --lookback-days 30 --format json
# 可选：限制到已知 Session ID；无需传 rollout 文件路径
maef usage report --auto-codex --all-projects --session-id <thread-id> --format json
```

默认使用 `CODEX_HOME` 或 `~/.codex`，读取本地 `session_index.jsonl` 的 ID 与更新时间，再在 `sessions/` 内按 Session ID 定位 rollout，只读取被选 rollout 的元数据和 Usage 事件。默认筛选当前工作目录、最近 30 天、最多 128 个 Session；可显式传 `--project`、`--all-projects`、`--session-id`、`--from` 与 `--lookback-days`。项目归属仅来自 rollout 中的 `session_meta.payload.cwd` 精确目录边界，不从目录名或会话标题推断。输出只包含匿名项目 ID，不输出路径、标题或对话正文。显式 `--source-format codex-native --source ...` 仍可用于离线复核。

已通过真实脱敏证据验证的 rollout 版本为 `0.178.0-alpha.5`、`0.179.0`、`0.179.0-alpha.5.1`。旧版 `event_msg/token_count` 只作累计快照，首快照是观测基线而非 Session 起点；新版 `token_usage_record` 按 Response 去重，并与 Thread 最终快照逐字段对账，重叠的 `token_count` 不重复计量。版本未知或语义未验证时拒绝解析。`codex exec --json` 的 `turn.completed.usage` 只通过显式 `--source-format codex-exec-json` 读取，按 Thread 累计快照处理，首快照不能作为完整用量，也不得与同一 Thread rollout 报告相加。

采集器不调用模型、不联网、不运行后台服务、不修改 Codex 文件。每个输入使用 no-follow 安全打开、限制单行与总字节、限制索引行数及目录项数；活动文件只接受完整 JSONL 行，若读取期间文件变化或尾行不完整，则相关完整统计降为 UNKNOWN。索引没有工作目录字段时，必须读取候选 rollout 的首条元数据才能做项目筛选；无可验证 cwd 的会话不纳入项目报告。符号链接索引、目录或 rollout 被拒绝。

`token_usage_record` 可提供观测到的 Response、Turn、Thread、Model 和来源字段；其总和与最后 Thread 快照一致只证明所选 rollout 内部一致，不证明整个 Session 生命周期已完整落盘。Session 起点、跨进程覆盖完整性、Desktop 重启后的完整累计、父子 Agent Usage 是否包含彼此、Cloud 实际用量、真实费用均不由此推断，分别保留 UNKNOWN。Desktop 的 0.179.0-alpha.5.1 结论来自独立验收记录和脱敏摘要；本地解析格式与 CLI rollout 一致，不表示 Desktop 来源路径或会话生命周期已由 MAEF 独立枚举。实际计费、Credits、订阅额度与 Token 统计分离。
