# G7 多环境数据源比较

本表按本轮测试与官方产品文档分开评估。`PASS` 只用于实际得到且复算的字段，不代表完整 Session 或所有账户具备同样能力。

| 来源 | 自动采集 | Session/Turn | Token/Cache | Model | 父子 Agent | 实际费用 | 当前判断 |
|---|---|---|---|---|---|---|---|
| Mac CLI `exec --json` | 显式捕获 stdout 可行 | thread 有，turn id 缺 | 累计快照可得 | 流中缺 | 父侧 receiver 可见，子端该流无 usage | 无 | `PARTIAL`；恢复差分历史实验复用 |
| Mac 本机 rollout 0.179.0 | 精确 Session ID 可受控发现 | session/thread/turn/response ID 有 | 每 response 与 thread 累计有，cache/output/reasoning/total 字段实测存在 | 每 usage row 有 | 父子 thread/link 有；可加性未证明 | 无 | 单 thread 观测统计原型 `PASS`，完整覆盖与父子合计 `UNKNOWN` |
| Codex CLI TUI | 未单独验证 | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | 未用 exec 结果替代 TUI |
| Cloud Codex CLI | 0.179 最小 task/resume 输出可读；当前 executor 的官方 list 命令受 enforced egress 403 阻断 | 之前最小样本可复用 resume ID；当前宿主注入执行上下文 ID，但映射未证 | 0.179 最小样本全零且无 rollout，不作真实 usage；当前无 Token 事件 | `UNKNOWN` | `UNKNOWN` | 无真实值；app-server schema 只声明字段 | `UNKNOWN`；网络 allowlist 与只读/缺失状态库阻断，详见 G7_CLOUD_ROOT_CAUSE_REPORT.md |
| Codex Desktop | 本宿主无法程序化访问 | `UNKNOWN` | Usage UI 文档存在，原始 Token 接口未证实 | UI 文档可能按模型聚合，当前账号未实测 | Top chats UI 描述含子任务，但可分拆状态未知 | Credits/估算 UI 不是实际账单 | `UNKNOWN` 自动采集 |
| ChatGPT Usage / Analytics | UI 可人工查看；API需企业权限 | Analytics 按日聚合，不是原始逐 Turn | 视产品/权限有聚合指标；事件 schema 未验证 | 官方描述有模型维度 | Top chats 聚合可能含子工作，不等于独立归因 | 页面估算/credits 与账单区分 | 自动取数须 workspace 权限；当前账号未实测 |
| OpenAI Agents API trace | 对由该 API 创建的自有运行可程序化导出 | trace/session/turn 有 | API telemetry 能含 Token | 可从 trace 元数据 | API agent span 有层级 | 不自动提供订阅 Codex 账单 | 仅是另一个产品运行时，不能替代 Codex Desktop/Cloud |

## 关键口径

- `input_tokens` 和 `cached_input_tokens` 按源字段分别报告；cached 是子集。
- 0.179.0 rollout 中 response usage 与旧式累计事件重叠；原型只把 response usage 纳入汇总，并用线程快照做交叉核对。
- 单线程 response sum 等于线程末次累计快照，只证明这份被读取文件内部一致；不证明其他日志片段未缺失。
- D 父/子各自的小计可复算，合计仍 UNKNOWN；不依据相同模型、同一 root turn 或父子链接推导无重叠。
- 未见实际费用事件。估算 rate-card 成本和产品 Credits 必须与真实结算金额分列。
