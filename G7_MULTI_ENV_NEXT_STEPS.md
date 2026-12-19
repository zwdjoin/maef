# G7 多环境采集下一阶段建议

1. 先由独立 Reviewer 审查 `usage_codex.py` 对 0.179.0 的适配，重点审计 overlapping snapshot 处理、allowlist discovery、schema metadata 校验和父子 UNKNOWN 行为。
2. 对同一响应重复出现、冲突 response ID、线程快照回退、缺中间行、截断文件、未知 CLI 版本补充失败 fixture。未知版本必须停止解析。
3. 若要扩展自动发现范围，先给用户明确配置的 Codex sessions root 或 session ID filter；默认不扫描和读取历史无关 Session。
4. 单独申请并实测 Mac TUI；不把 `exec --json` 或 rollout 结果冒充 TUI 结果。
5. Cloud/ChatGPT Usage 需要官方支持的接口与最低权限凭据。没有权限时保持 UNKNOWN；管理 API 聚合值与单 Session raw events 并列，不混算。
6. 原生 usage、产品 Credits、按 rate card 的估算费用、实际结算费用分开存储；不能互相转换或互相填补。
7. 只有当 Codex 明确保证 thread/parent-child 计量边界，或源提供可核验的包含标志，才允许父子 Agent 合并总量。
8. 要将 envelope 纳入稳定 MAEF schema，先提出向后兼容 schema 版本设计；本 PR 原型的附加 provenance 字段当前不是 MAEF 稳定 API。
9. PR #124 已于 2026-12-19 合并；后续 Cloud 根因工作在独立 Draft PR 中继续。管理员需决定是否允许精确 chatgpt.com egress，或提供 metadata-only app-server/session store。不得索取 credential 文件；只有官方入口实际返回真实 Session/usage 后才实现 Cloud reader 并开展独立复算。
