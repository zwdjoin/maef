# MAEF G7 多环境 Codex 用量采集能力报告（进行中）

## 范围与证据基线

PR #124 检查时仍 open、draft、未合并。远端 main 为 3f6c925687261d42fc063b763089b8faad0a18fd；PR head 为 b10a8c51758b6f4286d6ff817a1dac9eaef3126c。已有 CLI 0.179.0 三轮累计差分证据、原始 JSONL、stderr、独立复算脚本及 SHA-256 清单全部保留，未重做实验。原始报告 G7_CODEX_CAPABILITY_REPORT.md 未覆盖。历史复算不能证明 Session 从起点开始完整采集。

统一规范草案见 MULTI_ENVIRONMENT_USAGE_CONTRACT.md。MAEF 核心已有规范化 response/cumulative 事件、快照差分、冲突去重和 UNKNOWN 传播；usage_codex.py 仅适配 0.178.0-alpha.5 rollout JSONL，不兼容 PR #124 的 0.179.0 codex exec --json 流。没有证据证明自动发现已实现。

## 环境能力矩阵

| 环境/模式 | Token/Session | Turn、模型、Agent | 费用 | 状态 |
|---|---|---|---|---|
| Mac Codex CLI exec --json | 已存真实流有 Thread ID 与累计 input/cache/cache-write/output/reasoning；完整起点和异常恢复完整性未知 | 命令分片可区分受控 Turn；无稳定 turn_id、model_id；父流有 receiver thread UUID，子用量未取得 | 实测无实际费用 | PARTIAL；历史差分可复算，不重做三轮实验 |
| Mac TUI | 无数据接口证据 | 未验证 | 未验证 | UNKNOWN |
| Cloud 执行容器中的 CLI | CLI 0.172.0-alpha.2；CODEX_HOME 下标准历史目录不存在；公开 app-server thread/list schema 存在但状态 DB 打不开 | 无可读 Thread；实际 Token/Session 未取得 | schema 声明 thread/token-usage 通知字段；实际 model、parent、child usage 未读取 | schema 声明账户用量字段，实际账单值未取得 | UNKNOWN；本轮有 403 和只读状态库失败证据，详见 [Cloud 专项报告](CLOUD_CODEX_USAGE_VALIDATION.md) |
| 平台托管 Cloud Codex Session | 官方 codex cloud list 对当前环境返回 403 Domain forbidden；无原始 Cloud task/事件 | 未发现记录 | 未验证 | 未验证 | UNKNOWN（网络策略阻断） |
| Codex Desktop | 未操作私有存储；PR #124 历史 app 访问被宿主策略拒绝 | UI/Skill 展示不代表用量 API；模型和子 Agent 未验证 | 未验证 | UNKNOWN |
| ChatGPT 官方 Usage | 本轮未访问 Usage 页面；无本会话可用官方 connector/API 证据 | 功能、产品、模型、Top chats/View usage 和导出均未实测；子 Agent 未验证 | 未检查 | UNKNOWN |

UNKNOWN 表示本轮无足够授权数据和观测，不代表功能不存在。现有证据不能说明全部环境自动可采，也不能给出完整模型、Agent、费用或总量准确率。

## 原型与验收状态

- MAEF 核心支持显式导入标准化记录、累计快照差分、重复/冲突检查、完整性传播和离线报告；来源发现不是现有功能。
- rollout 适配器是显式指定文件的单 Session 只读投影，有版本白名单和首快照 UNKNOWN 保护；不是目录自动扫描或多环境采集器。
- CLI JSONL 适配有真实数据可行性证据但尚未实现。可基于存档原始证据开发显式 schema 适配器；不做全局扫描。
- Cloud/Desktop/Usage 需各自通过官方支持 API、用户授权导出或允许的 UI 实测。不得读认证库、抓内部接口、从 Credits 推 Tokens 或以合成夹具作为环境通过证据。

| 验收项 | 状态 | 缺口 |
|---|---|---|
| 统一字段契约、逐字段来源和可信度 | PARTIAL | Draft v1 已写，未完成对 MAEF 产品 schema 映射 |
| CLI 单轮及累计差分 | PARTIAL | 复用历史证据；完整 Session 起点未知 |
| 跨进程正常恢复 | PARTIAL | 历史受控路径通过；异常中断/丢片段未测 |
| 父子 Agent 用量和去重 | UNKNOWN | 缺子端 usage 与包含关系 |
| Cloud 原生自动发现/事件读取 | UNKNOWN | 官方 CLI 命令受 403 阻断；app-server 读取受 state DB 文件权限阻断 |
| TUI/Desktop/官方 Usage 自动采集 | UNKNOWN | 无程序化数据源证据 |
| 事件去重、断点、多源重叠 | PARTIAL | 核心算法有；真实来源事件身份未映射 |
| 模型与实际费用 | UNKNOWN | CLI 缺字段，其它来源未取得 |
| 多环境原型可用性 | PARTIAL | 仅已有受限 rollout adapter，不是多环境 |
| 原始证据与哈希 | PASS（已有） | 原证据保留；本轮需复核哈希 |

## 下一步

1. 评审契约到 maef_usage_event.v1 的映射，规定缺失字段为 UNKNOWN。
2. 基于已存 CLI JSONL 实现显式版本化适配器，并用原始 SHA 固定夹具测试重复、缺 Turn/字段、累计下降、截断和恢复快照；不外推其它版本。
3. TUI、Cloud CLI/托管会话、Desktop、Usage 分别寻找官方支持来源；无来源即记 UNKNOWN，不绕过权限。
4. 独立评审解析与统计逻辑，测试绑定提交；无共享事件 ID 的多源数据分开报告。
5. 本阶段不升级消费项目、不改 0.4.0 资产、不合并 main、不发布。

## 当前批次

2026-12-19：云端环境 ready。恢复隔离 worktree /workspace/maef-g7-pr124。基线 PR head dc45086e1d6d5ab9cdf91a32ac70ec06e6bcf46d；Cloud 探针检查 CLI 0.172.0-alpha.2、官方 Cloud list 403、公开 app-server schema，以及 metadata-only thread/list 因 state DB 无法打开而失败。存储/目录没有被改写，未读取会话正文。Cloud 数据结果详见专项报告；Mac TUI、Desktop 和 ChatGPT Usage 仍是不同环境，未在本轮验证。
