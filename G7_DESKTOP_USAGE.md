# G7 Codex Desktop 用量采集验证

状态：自动采集 `UNKNOWN`。

## 本环境可证据

之前尝试使用当前 Codex Desktop 会话的 Computer Use 获取应用/页面状态，宿主对 `com.openai.codex` 的 app 访问返回安全策略拒绝。未读取 Desktop 私有数据库、日志、认证信息或未经授权的接口，也未通过嵌套 CLI 模拟 Desktop。手工打开或读取项目中的 `SKILL.md` 不能证明 Desktop 原生 Session 加载。

本轮没有可支持的 Desktop 会话导出接口或连接器。因此无法将本次 Desktop Session 与本地 rollout、Token、模型或子 Agent 记录关联。

## 官方文档能力与边界

OpenAI 帮助文档说明 ChatGPT Usage / Codex Usage 界面可显示 Usage history、按模型统计、Top chats，以及特定 chat 的 View usage；部分视图显示 Credits 或估算费用。文档说明 Top chats 可纳入 subagent 工作，但这是产品 UI 能力描述，不等于可程序化读取单个 Desktop Session 的原始 Token 事件，也不等于已经验证此账号具备相同功能。

- [Using Codex with your ChatGPT plan](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)
- [Reviewing Work and Codex usage and using Personal Analytics in ChatGPT Desktop](https://help.openai.com/en/articles/20001478-reviewing-work-and-codex-usage-and-using-personal-analytics-in-chatgpt-desktop)
- [Exporting your ChatGPT history and data](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)

## 当前状态

| 能力 | 状态 | 说明 |
|---|---|---|
| 项目级 Skill 文件发现 | `UNKNOWN` | 本轮没有可读取的 Desktop 加载状态/来源证据 |
| Desktop Session 用量程序化读取 | `UNKNOWN` | 当前宿主阻止 UI 检查，未取得官方可调用 connector |
| 单会话 Credits | `UNKNOWN` | UI 文档提及 View usage，但未核验当前用户会话 |
| 原始 Token 与 cache 字段 | `UNKNOWN` | 未获得导出/API 记录 |
| 实际模型 ID | `UNKNOWN` | 未获得可关联到本次响应的原生 usage 事件 |
| 子 Agent 与父子归因 | `UNKNOWN` | 文档提及 Top chats 汇总 subagent；单会话事件/计量边界未取得 |
| 实际费用 | `UNKNOWN` | Credits 或估算费用不能等同已结算金额 |

这是本轮观测限制，尚不能归类为 MAEF 产品实现缺陷。没有证据证明 MAEF 的本地 Codex rollout 解析存在 Desktop 数据入口，也没有证据证明 Desktop 提供该入口。保持延期，不绕过宿主权限。
