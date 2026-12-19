# MAEF G7 多环境 Codex 用量采集能力报告（进行中）

## 范围与证据基线

PR #124 检查时仍 open、draft、未合并。远端 main 为 3f6c925687261d42fc063b763089b8faad0a18fd；PR head 为 b10a8c51758b6f4286d6ff817a1dac9eaef3126c。已有 CLI 0.179.0 三轮累计差分证据、原始 JSONL、stderr、独立复算脚本及 SHA-256 清单全部保留，未重做实验。原始报告 G7_CODEX_CAPABILITY_REPORT.md 未覆盖。历史复算不能证明 Session 从起点开始完整采集。

统一规范草案见 MULTI_ENVIRONMENT_USAGE_CONTRACT.md。MAEF 核心已有规范化 response/cumulative 事件、快照差分、冲突去重和 UNKNOWN 传播；usage_codex.py 仅适配 0.178.0-alpha.5 rollout JSONL，不兼容 PR #124 的 0.179.0 codex exec --json 流。没有证据证明自动发现已实现。

## 环境能力矩阵

| 环境/模式 | Token/Session | Turn、模型、Agent | 费用 | 状态 |
|---|---|---|---|---|
| Mac Codex CLI exec --json | 已存真实流有 Thread ID 与累计 input/cache/cache-write/output/reasoning；完整起点和异常恢复完整性未知 | 命令分片可区分受控 Turn；无稳定 turn_id、model_id；父流有 receiver thread UUID，子用量未取得 | 实测无实际费用 | PARTIAL；历史差分可复算，不重做三轮实验 |
| Mac TUI | 无数据接口证据 | 未验证 | 未验证 | UNKNOWN |
| Cloud 执行容器中的 CLI | 当前环境不是可确认的 Codex CLI session runtime；无授权公开 session 文件证据 | 未验证 | 未验证 | UNKNOWN；与平台托管会话分开 |
| 平台托管 Cloud Codex Session | 无可访问 telemetry 或官方导出证据 | 未读取 | 未验证 | UNKNOWN |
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
| TUI/Cloud/Desktop/官方 Usage 自动采集 | UNKNOWN | 无程序化数据源证据 |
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

2026-12-19：云端环境 ready。原始 workspace 为 MAEF main 的 work 分支 993d2ad，工作树干净。已创建隔离 worktree /workspace/maef-g7-pr124，分支 docs/g7-p0-codex-capability-report，起点 PR #124 head。当前仅新增契约草案及本报告；未改产品代码、未采集真实多环境数据。推送权限尚未测试。执行环境无可核验 Mac 主机、独立 Cloud Codex CLI session、Desktop 数据源或 Usage 导出，均保持 UNKNOWN。
