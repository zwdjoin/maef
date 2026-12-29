# G7 Codex 数据可行性建议

日期：2026-12-19

CLI：`codex-cli 0.179.0`

基线：独立 worktree `research/g7-p0-codex-data`，从检查时 `origin/main` `3f6c925687261d42fc063b763089b8faad0a18fd` 建立。未修改 main 或 G7 产品代码。

## 结论

**当前 Codex CLI 足以支撑“带覆盖范围声明的 Token 累计统计”，不足以支撑完全可信的全平台、按 Model/Agent 归因和实际费用统计系统。**

对 CLI，`codex exec --json` 提供完成 Turn 的累计 Thread usage：`input_tokens`、`cached_input_tokens`、`cache_write_input_tokens`、`output_tokens`、`reasoning_output_tokens`。同一 Session 的 `codex exec resume <UUID>` 延续同一个 Thread ID；相邻快照差分可在受控完整日志中复算各轮增量，且本次三轮差分和最终累计值一致。重复读取累计快照时直接求和会重复累计。官方 Codex 仓库维护者也说明恢复输出中的 usage 是累计 Thread totals。

这些证据只适用于本次观察到的 CLI JSONL 流，不构成 Desktop/Cloud/其他 CLI 持久化格式的兼容保证。当前 MAEF `usage_codex.py` 读取另一种 rollout `token_count` schema，不能直接摄取这次观测到的 CLI JSONL，应单独提出适配实现和版本策略；本任务不实施它。

## 分项决策

| 能力 | 结果 | 解释 |
|---|---|---|
| CLI 单轮 Token | PASS | 一个 fresh ephemeral Session 的 `turn.completed.usage` 有五项 usage 字段及 Thread ID；无 model ID、总 Token 或费用字段 |
| CLI 多轮累计 | PASS（受控样本） | 同一 Session 三个 Turn，经恢复后累计快照单调增加；独立差分之和与末次累计一致。必须保存完整有序事件并对累计快照差分，不能直接相加 |
| Session 恢复 | PASS（受控样本） | 结束首条 `exec` 后用 `exec resume` 完成两轮；Thread ID 不变，累计值保留。没有日志开头的一般 Session 仍不能证明起点 |
| 父子 Agent 归因 | PARTIAL | 父流可见一个子 Agent 调用和 receiver thread UUID，但父流无子 usage 及实际模型 ID；无法据此排除父子统计重复或遗漏 |
| Desktop 用量 | UNKNOWN | 当前 Computer Use 宿主拒绝对 Codex Desktop（`com.openai.codex`）的 app 访问；未进行 UI 测试，亦未绕过访问边界查看本地 Desktop 数据 |
| Model 归因 | UNKNOWN | 所有实测 JSONL 均无 model 字段；不得从模型配置、默认值或请求参数推断实际模型 |
| 真实费用 | UNKNOWN（CLI JSONL 明确无费用字段） | 当前 CLI 原始事件无金额；公开 Codex 仓库维护者答复亦称 Responses endpoint 不提供 Dollar cost estimates。其他账户计费页面/合同费用本次未访问 |

状态表严格只针对已测接口。真实费用能力若仅指 CLI 事件则是 FAIL（未提供）；整体费用来源记 UNKNOWN（未检查账户账单）。

## 推荐路径：分层统计

1. **继续 G7，但限定在明确的来源适配器。** 将当前 CLI `--json` 事件作为独立来源 schema；记录 CLI 版本、Thread ID、采集开始/结束状态、Turn 序号、最后累计快照、字段缺失、事件错误/中断。任意起点不明、快照下降、来源流不完整或版本未支持时，Session 总数必须 UNKNOWN。
2. **累计值只取最后可靠快照；增量按同一 Thread 的相邻快照差计算。** 首条快照只有在采集确认从 fresh Session 开始时才可作为零基线。跨 Session 汇总前，保留 `thread_id` 和 parent/child inclusion 状态；没有子 usage/包含关系证据时不要把父子计数合并成无重复总量。
3. **Model/Agent 维度不做伪归因。** 未得到事件内真实模型标识及子 Agent 自身用量前，记 UNKNOWN，并呈报未归因 Token 覆盖率。
4. **将 Token 与实际费用分离。** 按公开价目表换算只能叫估算费用，另列币种、费率版本、Token 类型、覆盖率；绝不称实际费用。真实收费数据需受支持的账单/用量数据源。
5. **Desktop 单独维持 UNKNOWN。** 不因 CLI 通过而推出 Desktop 通过。等待 Desktop 明确暴露受支持的 usage/export/API/日志接口，或通过允许的 UI 原生测试取得证据。
6. **避免将现有 parser 当作已经验证兼容。** 在单独获授权的 G7 实施任务中为 CLI JSONL 建适配器与回归夹具；解析器要能区分累计快照和每轮增量，保存原始 schema 版本与 evidence reference。

## 是否足以建立可信 Token 统计？

**部分足以。** 可以基于 CLI JSONL 建立“采集覆盖范围明确的 Thread 累计 Token 报表”；不能据此声称 Desktop 覆盖、完整任意 Session 起点、逐模型/逐子 Agent 的完全归因，或真实费用。推荐 B：采用分层统计并披露覆盖率；成本单列，未验证来源保留 UNKNOWN。G7 值得继续，但先定位为本地、确定性、可追溯的 CLI usage 导入与覆盖率报告，不宣称全平台完整审计。

## 限制与异常

- 本次 CLI 请求有 WebSocket 超时/重连；后续流出现代理返回的 TLS 证书域名不匹配错误，CLI fallback 到 HTTPS 后命令仍完成。该 transport 警告保存在原始 stderr/JSONL，不将其误作 Token 计数错误。
- 没有做 Desktop UI 测试；没有检查非本次生成的 Session、认证文件或配置。
- 没有测试账户收费页面、API 管理后台或组织账单。
- 未运行 MAEF 测试套件，因为任务是接口可行性实测，未改产品代码。

## 2026-12-19 多环境采集更新

本轮对照本机 rollout 后，调整 CLI 建议：除 `codex exec --json` 累计流外，0.179.0 本地 rollout 的 `token_usage_record` 已在真实 B/D Session 上验证，提供 response/turn/model/parent-child 原生字段。MAEF 原 adapter 的确存在该版本/事件缺口，本 PR 原型已添加版本受控解析、精确 Session ID 发现、响应去重、provenance、快照一致性检查和父子 inclusion 未知保护。

当前工具只对明确提供的 Session ID 解析，不做历史目录自动全扫。选定文件中的 response 和最终 thread snapshot 对得上，不代表全生命周期日志完整，因此只把它作为可追溯的 observed usage；完整任意 Session 总数仍 UNKNOWN。D 父/子分别可统计，但 inclusion 语义未经宿主正式保证，合并总量 UNKNOWN。0.179.0 的旧 token_count 快照与响应记录重叠，adapter 跳过旧快照作为汇总输入，独立交叉核验末次快照，防止重复计量。

Cloud CLI thread resume 可行但返回 usage 全零，本地没有对应 rollout，不能支持真实 Cloud 统计。Desktop UI/Session 数据访问受当前宿主阻止；ChatGPT/企业 Analytics 的官方文档有人工/聚合指标，但本轮没有账户连接器、Admin key 或逐事件接口证据。三者均不阻止继续完善本机 CLI adapter，但都保持 UNKNOWN。建议维持“Mac rollout 可用的受控原型 + 其他环境明确分层”的路线，而不是宣称统一全平台自动计量。

本轮 adapter 进入 MAEF runtime 后需同步 `skills/maef-native-development/sync.json` 的 runtime digests，否则仓库 CI 的插件构建会按设计失败。这不是 Skill 内容副本或正式使用配置变更；刷新使用仓库 verifier，并在 PR 中保留摘要更新证据。
