# MAEF 项目 Agent 约束

- 默认简体中文；代码标识符及 API 保留原样。
- 先读取 README、当前任务及适用的 docs 契约，严禁凭聊天记忆覆盖已批准基线。
- 小任务 Simple 单 Agent；较大任务 Standard；跨会话、高风险及多模块任务 Strict，按需委派，不机械创建所有角色。
- Codex 原生子 Agent 优先。不要为子 Agent 自建 `codex exec` 循环、私有模型路由或自动化消息服务。
- ChatGPT 讨论内容先进入知识 inbox；未获明确批准，不得将 proposed 变成 approved。
- UIM 当前 M0 未通过；SPEC-001 D1-D9 仅总体设计方向已确认，SPEC-002 仍需恢复；不得降低验收门禁。
- 修改代码前检查 Git 状态、范围和权限；不得覆盖其他 Agent 的未提交修改。
- 任何声称测试成功的结论必须有真实运行命令与证据。
- 任务结束写明修改摘要、测试结果、未验证项以及下一位 Agent 读取位置。
- 角色、权限和工作流见 `.agents/`；本文件尽量保持简洁以减少 Token 开销。
