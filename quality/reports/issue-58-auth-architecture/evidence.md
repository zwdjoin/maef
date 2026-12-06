# Issue #58 授权架构评审证据

## 基线与仓库状态

- MAEF `0.3.2`；GitHub main `16c30ba06eaa52a9b589fbda7a1ae3bbfcc7c125`。本轮在已推送验证分支 `codex/issue-58-auth-lifecycle-validation` 上做文档评审；基线与 origin/main 同步，没有运行代码修改。
- Issue #58 于 2026-12-06 通过 GitHub connector 重新读取：`OPEN`，标签 `status:verifying`；正文仍表示 OPEN/VERIFYING。最后返回的评论 `7433885085` 说明验收缺撤销/过期/冲突和独立新会话实证，要求开放并标记 blocked。标签/正文/最新评论描述不完全一致。本轮不改标签、不关闭 Issue。
- 用户在本聊天确认选择 C“分层混合型授权架构”作为本轮评审方向。该聊天指令不等于 ADR-001 细节、数据 Schema、宿主策略或实现已批准；尚未有新的 Issue 授权评论。

## 代码与规则定位

- `skills/maef-native-development/SKILL.md`：需求批准与实施授权分离、范围内不重复请求、撤销/过期/冲突时停止。
- `skills/maef-native-development/references/project-bootstrap.md`：阶段授权草案需要来源、范围、有效期、撤销和停止条件。
- `skills/maef-native-development/references/progress.md`：progress/recover 只做协调记录，不认证批准或授予执行权限。
- `docs/contracts/PROJECT_PROGRESS.md`：`changes` 只有 PROPOSED/AUTHORIZED 与 `source_ref`；该来源引用不认证主体。task 有 `change_ids`、`allowed_paths`、阶段、lease/测试/提交追溯等。
- `src/maef/progress.py`（changes/task schema validation、recover 的 `authorization_refs` 构造）：输出 `change_id/status/source_ref/authenticated:false`，不含 grant expiry/revocation/authentication check。
- `src/maef/tasks.py`：task SQLite 状态机、lease 与 fencing 负责同一任务执行竞争和旧 token 拒绝；不校验项目授权来源或工具写入路径。
- `src/maef/cli.py`、`src/maef/storage.py`：有显式 MAEF CLI 与任务操作入口，但没有统一 Codex tool wrapper 或 authorization precheck 命令。
- 上轮 `quality/reports/issue-58-auth-lifecycle/` 记录的 progress recover 与 85 项测试结果只用于确认已有边界；本轮没有重跑合成授权场景或重复执行相同测试。

## 外部宿主文档核对（2026-12-06）

- [Codex Hooks 官方文档](https://learn.chatgpt.com/docs/hooks)：对支持的 PreToolUse 工具调用，明确的 `deny` 可阻止操作；但存在专用路径例外，hosted tools 不走本地 hook，文档称 hooks 是 guardrail 而非完整 enforcement boundary。错误行为需按路径区分：MCP hook 的服务缺失/工具不可用/错误不会阻止操作；文档对 cloud orchestration 明确说明 PreToolUse 错误、超时或畸形响应可能让工具继续；PreToolUse 不支持的输出字段也会报错并继续调用。非 managed 插件 hook 需用户审查/信任。managed `requirements.toml` 可强制启用受管 hooks 并忽略非托管来源，但不自动证明所有工具路径已覆盖或验证。
- 同一文档说明 Work Cloud/cloud orchestration 对个人账户和本地 command/plugin hooks 有限制，只支持特定受管 Global MCP hooks；本报告据此把特定宿主执行方式标为 UNKNOWN，除非目标环境实测。
- [Codex approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security)：approval policy 与 OS sandbox 是两种机制；sandbox 在 OS 层限制命令的文件系统/网络能力。
- [Codex plugin hooks](https://developers.openai.com/plugins/build/plugins)：插件提供的 hooks 不会因安装/启用自动受信任，必须审查和 trust。
- [Codex sandbox design](https://openai.com/index/inside-the-codex-sandbox/)：Codex 使用 OS sandbox 限制进程能力，并强调由其他工具/环境外接执行的风险。

## 验证方法与范围

- 命令：`git status --short --branch`、`git rev-parse origin/main`、`git show`、`rg`/`sed` 对规则、源码、契约和测试只读定位；GitHub Issue 与评论通过 connector 读取；Codex 宿主能力通过官方文档核对。
- 本轮不执行自动化测试，因为不改代码或运行配置；文档的 `git diff --check` 会在独立评审前执行。
- 未检查或改变用户本机 Codex `hooks.json`/`requirements.toml`、Desktop 启用状态、插件缓存、hooks trust、MCP server 或组织管理员策略。当前实际 MAEF 宿主 hook 加载/强制状态为 **UNKNOWN**。

## 独立技术复核

- 独立只读复核对象：架构提案及 ADR 草案（源基线 `16c30ba06eaa52a9b589fbda7a1ae3bbfcc7c125`）。复核结论：没有阻止保留为 PROPOSED 的问题；要求收窄 Hooks 故障语义、不得暗示管理员配置自动构成完整强制、并把撤销与在途操作的竞态语义明确留作待决。本轮已据此修订相关文案。
- 复核者确认 `authenticated:false`、Task lease/fencing 与用户授权分离、当前无 MAEF 通用工具门禁的源码陈述符合基线。复核不构成 ADR 批准或实现授权。
- 独立复核后的文档检查：`git diff --check`；自动化测试未执行（无代码或运行配置变更）。
