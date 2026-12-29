# G7 ChatGPT 官方 Usage 数据源验证

状态：官方界面有人工可见 Usage 指标；本环境未获得可用的账户级程序化读取授权，自动采集状态 `UNKNOWN`。

## 官方资料显示

OpenAI 帮助资料描述：个人/工作区 Usage 页面可能按产品、模型显示使用趋势；Top chats 可显示 chat 粒度 usage，并把 subagent 工作包含在特定 Codex Top chats 视图中；Codex chat 的 View usage 可能显示 Credits 或估算费用。ChatGPT Desktop 的个人分析也能呈现模型/token 历史（如 uncached、cached、output），但该产品视图不代表每种计划/账号都可用，也不是自动导出的稳定事件协议。

对于适用的企业工作区，官方 Analytics API 能按日聚合 ChatGPT/Codex/Work usage；访问需要 workspace-scoped 管理密钥和相应权限。该数据是聚合分析，不等于原始逐 response audit log。Compliance API 属于有条件支持的合规审计接口；本轮没有账户授权或密钥，未调用。

- [Using Codex with your ChatGPT plan](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)
- [Reviewing Work and Codex usage and using Personal Analytics in ChatGPT Desktop](https://help.openai.com/en/articles/20001478-reviewing-work-and-codex-usage-and-using-personal-analytics-in-chatgpt-desktop)
- [ChatGPT Analytics API](https://learn.chatgpt.com/docs/enterprise/analytics-api)
- [Manage tenant in Admin Console](https://help.openai.com/en/articles/12289294-managing-your-tenant-in-admin-console)
- [Exporting your ChatGPT history and data](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)
- [Reviewing API usage and costs](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs)（这是 API Platform 组织的 API usage/cost，不可当作订阅 Codex/ChatGPT 帐户会话费用。）

## 字段能力划分

- 产品/模型/Top chats：可能通过个人或工作区 UI 人工查看；本轮不能自动采集，账号级可用性未实测。
- 每日产品/模型聚合：合资格企业工作区可能通过 Analytics API 取得；需要受限 Admin key，本轮未授权/未验证具体响应 schema。
- 单一 Chat 的 Credits/估算金额：官方 UI 可能可见；Credits 不换算 Token，估算费用不当实际结算。
- 原始逐 Turn/Response Token、Cache、Reasoning：未证明 Analytics API 提供逐事件细节；Usage 页面图表不能代替原始事件。
- 父子 Agent：Top chats 汇总可能含 subagent 工作，但无法证明可分拆父子 Token 或无重复合计。
- 正式计费金额：只接受适用账单/结算记录；本轮无权限读取，`UNKNOWN`。

ChatGPT 数据导出可以包括会话历史，但导出文件不是已验证的 Token usage schema。不要把 API Platform 的 Usage/Costs 接口误用为 ChatGPT 订阅使用量。
