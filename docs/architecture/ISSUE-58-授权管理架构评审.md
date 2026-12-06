# Issue #58：分层混合授权管理架构评审

**状态：评审提案；未批准、未实施。** 用户已确认采用“C：分层混合型”作为评审方向；不代表批准本文件的全部数据契约、宿主部署、权限或实施计划。

## 1. 范围、基线与当前状态

- MAEF 版本：0.3.2。
- 当前 `origin/main`：`16c30ba06eaa52a9b589fbda7a1ae3bbfcc7c125`。Issue #58 保持 OPEN；GitHub 当前标签 `status:verifying`，最新评论仍要求缺少撤销/过期/冲突及独立会话证据时维持 blocked。先前的合成场景结果只作背景，不重跑。
- 只读依据：`skills/maef-native-development/SKILL.md`、`references/progress.md`、`references/project-bootstrap.md`、`docs/contracts/PROJECT_PROGRESS.md`、`src/maef/progress.py`、`src/maef/tasks.py`、`src/maef/cli.py`、`src/maef/storage.py`、`tests/test_progress.py`。

## 2. MAEF 0.3.2 当前能力盘点

| 层 | 当前实际能力 | 授权相关限制 |
|---|---|---|
| Skill/协作规则 | 区分需求讨论、确认/批准、实施授权、执行、集成和正式验收；要求范围、允许动作/路径、来源、条件、有效边界明确；同一有效授权范围内不重复请示；撤销、失效、冲突或未知时停止受影响写入。 | 这是 Agent 行为规则，不是沙盒、身份认证或工具门禁。 |
| `progress` 账本 | `changes.status` 为 `PROPOSED/AUTHORIZED`；task 有 `change_ids`、`allowed_paths`、`stage`、revision/依赖及提交/测试引用。`source_ref` 是出处定位。 | 不表达可验证的用户身份、撤销事件、到期时间、授权对象/动作/子 Agent 委托；`AUTHORIZED` 与 `source_ref` 不认证批准。 |
| 恢复输出 | 还原任务/测试/PR/交接等项目进度；输出授权引用并明确 `authenticated:false`；需求验收单独呈现。 | `ready_to_resume` 不授予执行权限；没有在线授权状态核验和授权有效性判定。 |
| 任务运行时 | `src/maef/tasks.py` 的 SQLite 状态机实现任务 revision、lease、fencing token、start/verify/finish/recover。 | Lease 保护同一任务执行者并发，不代表用户授权；fencing token 不表示授权，也不限制写文件路径。 |
| CLI/执行入口 | `src/maef/cli.py` 提供显式 `progress`、`task`、`project`、`contract`、`knowledge` 等 CLI；MAEF 声明无无人值守模型调用。 | 没有 MAEF 通用 Codex runner、授权 check 命令或统一包住 shell、patch、MCP 的操作网关。Agent 可走其他工具路径。 |
| 宿主/仓库边界 | MAEF project scope-audit 能检查 Git 改动路径是否符合给定任务范围；Codex OS sandbox/approval 可限制命令和文件系统。 | 范围审计是事后/显式检查，不是运行前授权；宿主沙盒和用户审批与 MAEF 用户意图授权不是同一语义。 |

## 3. 推荐的分层混合架构（ADR 草案方向）

1. **用户授权权威层：** 由消费项目指定唯一认可的授权来源，例如经过项目权限验证的 GitHub 用户决策记录或受保护分支上的审批记录。授权原文必须指明允许范围；GitHub `status:*` 标签、Agent 自述、PR merge、任务 `DONE` 均不构成授权。MAEF 不创建审批引擎。
2. **项目追溯层：** 沿用现有需求/任务权威。任务关联现有 `change_id` 和 `source_ref`；源记录承载需求集合、动作、路径、条件、有效期和撤销方式。任务状态继续只表示执行进度。不要在每个任务复制一份可编辑授权状态。
3. **MAEF 确定性决策层：** 新增一个纯确定性 evaluator（拟议接口见第4节），把已核验的授权快照、任务绑定、操作类别、规范化目标和明确时钟作为输入，返回 `ALLOW / DENY / UNKNOWN` 及原因。它不批准授权、不认证未验证的来源、不自行推断空字段。`UNKNOWN` 对受保护写操作按拒绝处理。
4. **Codex 宿主拦截层：** 在支持并已启用/受信任的 Codex `PreToolUse` hook 中调用 evaluator；明确拒绝越权/过期/撤销操作。OS sandbox 负责物理文件/网络边界，MAEF evaluator 负责用户授权语义。两者职责不互换。
5. **执行/审计层：** 每次决策记录任务、操作、目标、授权源摘要/版本、策略版本、决策、时间和宿主证据。记录是审计线索，不是新的审批权威。对于必须保证原子检查-执行的高风险操作，必须经由能同时检查并执行的受控执行器；单独的 pre-hook 无法消除竞态。

## 4. 确定性运行时检查契约（草案）

```python
check_authorization(
    *, project_id, task_id, change_id, authorization_source,
    action, targets, actor_context, now_utc, policy_version
) -> AuthorizationDecision
```

`project_id` 必须用稳定仓库身份（host/owner/repo 或项目注册 ID），不能只用可能被复制/改名的本地绝对路径。`targets` 是根目录相对路径；检查前拒绝路径逃逸、未知根、符号链接跳转和无法完整解析的动态目标。`actor_context` 只接收宿主提供的身份/agent ID，不能相信任务输入里的 actor 字符串。`now_utc` 由可信调用方提供，格式标准化为 UTC；不让 evaluator 自行猜测时区。

对任意 Bash/shell 字符串，通用静态分析无法可靠求出全部写路径（变量、子进程、脚本、解释器、重定向和任意程序都能动态写入）。因此精确路径授权只能对结构化编辑/MCP 工具或有限、审查过的固定命令承诺；目标集不完整的 shell 写操作必须回 `UNKNOWN`/拒绝，或依靠 OS sandbox 的客观路径限制。不能仅从 `tool_input.command` 推断它只影响声明目录。

最小输入数据：

```json
{
  "schema_version": 1,
  "grant_id": "AUTH-...",
  "project_id": "github.com/org/repo",
  "source": {"uri": "...", "revision": "...", "digest": "sha256:..."},
  "source_trust": "VERIFIED|UNVERIFIED|UNKNOWN",
  "issued_at": "RFC3339 UTC",
  "expires_at": "RFC3339 UTC",
  "requirements": [{"id": "REQ-...", "revision": "..."}],
  "actions": ["file.write", "test.run"],
  "allowed_paths": ["src/**", "tests/**"],
  "conditions": [],
  "delegation": {"allowed": false, "agents": []},
  "revocation": {"state": "NOT_REVOKED|REVOKED|UNKNOWN", "source_revision": "..."}
}
```

上面的 `grant` 是规范化输入草案，不表示现有 MAEF schema 已支持。`source_trust` 和撤销状态必须由可信项目适配层提供；Agent/JSON 自己填成 `VERIFIED` 不可信。原始审批仍是权威，grant snapshot 是绑定摘要及执行所需字段的材料。

输出契约：

```json
{
  "decision": "ALLOW|DENY|UNKNOWN",
  "reason_code": "IN_SCOPE|OUT_OF_SCOPE|EXPIRED|REVOKED|SOURCE_UNTRUSTED|SOURCE_UNAVAILABLE|TARGET_UNRESOLVED|POLICY_UNAVAILABLE",
  "grant_id": "AUTH-...",
  "grant_digest": "sha256:...",
  "task_id": "TASK-...",
  "action": "file.write",
  "normalized_targets": ["src/module.py"],
  "checked_at": "RFC3339 UTC",
  "policy_version": "..."
}
```

分类：来源未验证/过期、被撤销、时钟不可用、目标/范围无法完整解析、策略或数据缺失 → `UNKNOWN` 或明确 `DENY`，不得 ALLOW；在范围内且来源可信、时效有效、未撤销 → `ALLOW`。不能用需求 `APPROVED`、任务 `READY/DONE` 或 lease/fencing token 替代任何条件。`ALLOW` 只意味着这次被检查的操作符合该输入快照，不代表测试通过、产品验收或对宿主旁路的完整防御。

## 5. 威胁模型

| 威胁 | 例子/影响 | 主要防护与边界 |
|---|---|---|
| 伪造授权来源 | PR 内容、任务文件、Agent 自述写 `approved=true` | 只接受项目认可来源；必须核对身份/权限/来源摘要。MAEF progress 字段不认证身份。 |
| 复用旧授权 | 旧分支/Worktree、缓存快照在撤销后继续用 | 每次受保护动作重新解析源状态；未知或不可达 fail-closed；绑定 grant/source revision 和项目 ID。 |
| 授权范围扩大 | 新增需求、改变 allowed_paths、路径通配符逃逸 | 原授权按需求/动作/相对路径绑定；扩展必须有新用户授权；根外/链接/动态目标拒绝。 |
| 工具绕过 | 直接 Shell、MCP、其他本地函数、宿主云工具或用户在终端执行 | hook 覆盖并非全部工具路径；受保护环境需 managed hooks、最小 OS sandbox 和控制其他入口。无全入口控制时只可声明 guardrail。 |
| Hook 失效放行 | 缺钩子、未信任、关闭、超时、格式错误 | 对受支持工具，明确 `deny` 可阻止调用；但官方文档明确指出 hosted/cloud 特定场景的 PreToolUse 错误、超时、畸形响应可能让工具继续，MCP 服务缺失/不可用也不阻止。不能把所有 hook 错误概括成同一行为；本地配置亦不保证不可关闭。没有逐宿主、逐工具路径负向验证时不得声称已强制。 |
| TOCTOU 竞态 | pre-hook 检查后、文件写入前用户撤销 | hook 检查与实际工具副作用不原子。**待裁决语义**：候选方案是“撤销被权威来源确认后拒绝后续检查，已经放行且开始的操作可能完成”；本轮不把它定为已接受规则。立即中止在途操作需受控执行器/进程终止能力。 |
| 多 Agent 委托扩大 | 主 Agent 给子 Agent 口头传递全量授权 | 默认不委托写权限；子 Agent 每次操作走同一 gate。显式委托仅可子集，要求父 grant 标明允许、agent ID 明确、期限不晚于父 grant。 |
| 并发更新丢失 | 两个 Agent 同时写撤销/授权记录，后写覆盖前写 | 用户授权记录单点权威；任务进度使用现有 revision/CAS；grant 变更不可由多个执行 Agent 并发写。v3 文件锁只本地同目录，不提供跨设备 CAS。 |
| 身份/项目混淆 | 多个 clone、worktree、fork 或相同 task ID | 绑定 repo identity、task/change ID、源 revision；路径仅作定位；fork/新项目需重新核对范围。 |
| 授权与任务状态耦合 | `DONE`/lease/fencing 被当成授权 | 两种语义单独建模；授权失效只阻止新受保护操作，不篡改已完成工作证据/需求状态。 |

## 6. 持久化方案比较

| 方案 | 优点 | 风险/成本 |
|---|---|---|
| 独立授权 JSON/DB | 授权生命周期清楚，容易做 revocation/current grant lookup | 第二状态权威、与任务进度双写不一致、跨文件恢复复杂；数据库明确不采用。 |
| 每个任务状态文件复制授权完整对象 | 单任务恢复时上下文齐全 | 同一批 grant 被多份复制，撤销时易有漏更新/旧副本；并发时权限快照分叉。 |
| 项目原有授权权威 + 任务现有引用（推荐起步） | 不加数据库/审批引擎，不复制授权；task 的 `change_ids`/`source_ref` 已用于追溯；撤销仍回到唯一权威来源 | 要求消费项目明确权威文件/服务及身份验证方式；离线/来源不可访问时不能声称授权有效。若现有记录没有完整 grant 字段，项目侧需补原权威文档，而不是假装 progress 已有。 |
| 任务引用 + 派生只读快照（可选后续） | 提升离线可读性，可绑摘要/版本/更新时间 | 快照不能提供撤销即时性或真实性；必须标注 freshness，过期为 UNKNOWN。需要批准持久化 schema 后再实施。 |

推荐不建立独立授权数据库或 second source-of-truth。授权正文继续留在项目已批准的权威记录；当前 MAEF 任务只引用该来源。纯函数/evaluator 不持久化决策状态。若后续性能或离线需求证明必须有投影，先设计与来源同步、revision 和陈旧失效规则并批准 schema。

## 7. 撤销、时效、并发与执行边界

- 新 grant/amendment 创建新 revision；不在历史记录上静默扩大需求、路径或动作。旧 grant 保留可追溯；新增需求需明确补授权。
- 撤销事件由授权主体写回权威来源，覆盖旧 grant；受影响任务切换 `BLOCKED` 是执行状态，不是批准状态，不删除既有成果。
- TTL/过期只使用可信 UTC 输入；来源时区缺失、时钟失真或只能用过期缓存判断时结果为 `UNKNOWN`。过期不能靠续租或任务恢复重置；需要新授权。
- 并发 Agent 共享只读 grant 引用；写任务状态沿用现有 expected revision。一次授权如果未明确允许委托，不自动继承给子 Agent。多 Agent 并发不是“获得多份额度”。
- pre-hook 对调用前快照作决定，不能给随后的 shell/patch 原子上锁。短 TTL、每次调用刷新和变更代次只能缩小窗口，不能消除窗口；若必须强保证，受保护操作必须经同一执行器完成核验和副作用，或者使用 OS/仓库管理控制。
- **待裁决的有限保证候选：** 一次工具调用被 gate 放行后视为已开始；撤销从权威源确认后拒绝后续调用；不承诺回滚或终止正在执行的子进程。此为待选语义，不是本轮已批准规则。更强的 in-flight 中断语义需单独批准和专门执行器。

## 8. Codex CLI/Desktop 实际可行性

截至本评审时间，官方 Codex Hooks 文档说明 `PreToolUse` 可针对 Shell、`apply_patch`、MCP 和大多数本地 function tools 返回 `deny`；因此 CLI 和本地 Codex Desktop 存在对受支持调用执行前拦截的宿主机制。覆盖表有专用路径例外，hosted tools 不走本地 hook。故障语义依路径而异：文档明确指出 MCP hook 的服务缺失/工具不可用/错误不会阻止操作；Cloud orchestration 中 PreToolUse 错误、超时、畸形响应可能让工具继续；某些不支持的 PreToolUse 输出字段也会导致报错后继续调用。非托管 hook 必须由用户审查/信任，用户可关闭 hooks。故不能仅凭存在普通 plugin hook 宣称 fail-closed。

官方文档给出的管理员控制包括通过 managed `requirements.toml` 固定 hooks 开启并限制为 managed hooks；这证明策略可以被管理员配置，不能单独证明目标环境已部署、每条工具路径都命中或绕过路径不可用。Cloud orchestration 的限制不同：个人账户不使用 enterprise global MCP hooks；Work Cloud 本地电脑执行时只支持受管全局 MCP hook，不支持本地 command/plugin hook。具体某个用户的 CLI/Desktop 是否装载 hook、管理员是否强制以及每类工具覆盖是否完整，当前仓库及本机并未验证，标记 **UNKNOWN**。

现行 Codex 安全模型仍以 OS sandbox 约束文件/网络等客观能力、approval policy 管理额外权限请求；它不是项目级任务授权系统。普通 MCP/user/project hook 可以作为可用性防护，但不能抵挡有权修改配置或换用其它工具路径的本地用户/Agent。能力状态建议分为 `POLICY_CHECK_ONLY`、`HOST_HOOK_CONFIGURED`、`HOST_HOOK_VERIFIED`、`ADMIN_POLICY_APPLIED`、`ENFORCEMENT_VERIFIED`。`ADMIN_POLICY_APPLIED` 只表示管理员策略证据存在；只有对声明覆盖的工具路径、旁路方式和故障模式逐项实测，才可称这些路径 `ENFORCEMENT_VERIFIED`。这不构成对未覆盖/可绕过路径的全局保证。没有实际证据时状态为 UNKNOWN。

官方依据：
- [Codex Hooks：事件、拒绝语义、覆盖范围和限制](https://learn.chatgpt.com/docs/hooks)（PreToolUse、Tool coverage、hooks trust、managed hooks、cloud/local 区别）。
- [Codex approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security)（OS sandbox 与 approval policy）。
- [Codex plugin hook packaging](https://developers.openai.com/plugins/build/plugins)（插件 hooks 需显式审查和 trust）。
- [Codex sandbox design](https://openai.com/index/inside-the-codex-sandbox/)（sandbox 技术边界及工具外接路径风险）。

## 9. 阶段实施计划（均未获实施批准）

| 阶段 | 目标/产物 | 验收 | 决策依赖 |
|---|---|---|---|
| A 契约与信任来源 | 收敛数据字段、错误模型、可信来源 provider、身份核验、日期/撤销语义和保证等级 | 每个字段有权威来源；无批准/来源未知不 ALLOW；契约独立评审 | 用户/项目负责人确认可信审批来源及可信授权主体 |
| B 纯确定性 evaluator | 输入规范化 grant snapshot/task/action/targets/time，输出三态决策；不做 IO/approve | 单元测试覆盖正常、未知、伪造、撤销、过期、扩围、symlink、并发快照版本与路径别名 | A 批准；不涉及 host 配置 |
| C 本地 Codex hook adapter | 对 `apply_patch`、Bash、MCP 与实际支持的本地工具调用前检查 | 真 CLI/Desktop 宿主负向试验；钩子缺失/未信任/关闭、超时/错误、云/托管工具、绕过路径均不得虚称强制；支持路径明确 deny | 选择个人 advisory/local policy 或组织 managed-enforced；修改配置/宿主安装需另授权 |
| D 强保证执行器（可选） | 对高风险结构化工具调用执行 check+effect 原子操作 | 撤销/执行竞争试验能证明定义的线性化边界 | 若即时撤销或精确写集原子性是要求，需单独批准新执行接口/权限部署 |
| E #58真实验收 | 真实用户授权的多个需求、部分恢复、撤销、期限、扩围、冲突、多 Agent、独立新会话 | 精确固定 host/version，证据绑定提交与授权源；没有模拟代替真实宿主结果 | 完成 A–C 并取得试点项目授权 |

推荐成本：A 小；B 中；C 中到大（因不同本地/Cloud hook profile和完整覆盖矩阵）；D 大且可后置；E 中。最大风险不是数据格式，而是 trust root、工具旁路、hook 可关闭和检查/执行竞态。以上仅为相对估算，不是工期承诺。

## 10. 需要进一步批准的决策

1. **权威批准源与批准身份：** 推荐先指定一处消费项目权威记录及受信任审批人/权限判定方式。若不指定，运行时只能返回 UNKNOWN，不能根据 Issue 标签或 Agent 自述放行。
2. **授权有效期与撤销时效：** 推荐 UTC 到期时间。候选语义是权威来源确认撤销后拒绝后续检查；已放行并开始的操作可能完成。该语义尚待用户/项目授权主体确认；若要求立即中止在途写入，需另批 D 强保证执行器。
3. **宿主保证级别：** 推荐先实现确定性 evaluator + 可选本地 hook，不承诺通用强制；只有管理员 managed hooks/受控执行器启用并实测通过的项目，才可标为 enforced。
4. **持久化：** 推荐第一阶段复用项目授权权威和现有 task `change_ids/source_ref` 引用，不建独立数据库；若授权原文无法表达必需信息，再由消费项目维护者批准修改其权威记录，MAEF 另行批准任何通用 schema 扩展。
5. **多 Agent 委托：** 推荐默认不向子 Agent 授予写权限；需要委托时必须在父授权中明确允许 Agent ID 和授权子集，子 Agent 操作重走同一检查。

本文件及关联 ADR 只是架构评审提案。用户已确认分层混合方向 C，但尚未批准上述细节、schema、运行时代码、宿主配置、权限或生产采用。
