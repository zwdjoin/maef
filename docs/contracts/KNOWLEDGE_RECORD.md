# MAEF 知识记录契约 v1

## 用途与边界

本契约规定显式捕获的项目知识如何保留来源、主题和生命周期。知识文件与项目的 Git 文档是可审阅资料；`.maef/runtime/state.sqlite3` 是本地生命周期索引。文件中的最新状态快照可随项目 Git 记录提交，使拒绝、冲突和批准依据可供其他工作区读取；索引与文件快照不一致时保留两边并报告，不能自动覆盖。二者都不是需求批准、实施授权或正式验收的身份认证机制。

MAEF 不自动读取 ChatGPT/Codex 对话。只有用户明确要求保存，且 Agent 能读取所需来源时，才捕获。无法定位来源时不得补造会话链接、消息 ID、时间或批准人。

## 记录结构

知识捕获保留现有字段 `id`, `category`, `source`, `source_ref`, `sha256`, `rel_path`, `state`, `proposed_target`, `created`。`topic_id` 和 `title` 是新增的可选字段：二者必须同时提供；`topic_id` 用小写字母/数字及点或连字符组成，稳定代表主题而非某次捕获；`title` 最长 200 字。`relations` 是可选的显式引用列表，类型限于 requirement/decision/issue/document/knowledge，最多 100 项。重提已否决主题时，可用 `knowledge` 显式引用旧捕获 ID；MAEF 不自动推测新旧主题关系。旧记录迁移后主题和关系字段为空，不能自动猜测。

捕获 Markdown 首行使用 `version=2`，记录 ID、类别、不可变的捕获状态、最新生命周期状态、可追溯的 actor/evidence、显式关联 ID、提案目标、来源、主题、标题、关系、正文 SHA256 和捕获时间；字段按 URL 百分号编码。状态转换只更新元数据头，不改正文或其 SHA256。该头是可提交的当前状态快照，不保存完整事件历史；SQLite events 是本机操作日志。若文件状态与本地索引不同，`knowledge reconcile` 报告冲突，不自动选边。旧格式首行仍可读取。经批准发布的文档包含当前状态快照和批准引用。来源引用 `UNKNOWN` 表示来源无法定位，不得将其解释为真实链接。

正文按需要使用以下小节，未涉及可省略：`事实`、`假设`、`推导`、`决策`、`反对意见`、`未决问题`。每项决策应指出来源和批准状态；不要把 Agent 建议写成用户决定。禁止保存密码、Token、私钥或其他访问凭据。

## 生命周期

| 状态 | 含义 | 允许后续操作 |
| --- | --- | --- |
| `CAPTURED` | 已显式保存，且来源引用可定位 | 可提交为 `PROPOSED` |
| `UNKNOWN` | 正文已保存，但来源引用为 `UNKNOWN` | 只能查阅；补充来源应形成新的捕获记录 |
| `PROPOSED` | 已提交为待评审文档候选 | 可由明确依据批准或否决 |
| `APPROVED` | 有明确批准主体及可追溯依据 | 可按目标路径发布；不等于实施授权 |
| `REJECTED` | 对该候选有明确否决依据 | 不可重新批准；重新提出应创建新捕获并保留关系 |
| `CONFLICT` | 两条同主题的未批准记录经明确标记存在冲突 | 两条记录均保留；不能批准或发布 |
| `PUBLISHED` | 精确批准内容已写入声明的正式文档目标 | 作为知识发布事实；不等于代码实现或产品验收 |

批准只能针对捕获内容的精确 SHA256。内容变化会使旧批准失效。`CONFLICT` 必须由调用者提供两条记录、记录人和可追溯说明；MAEF 不做语义矛盾推断。解决冲突应另建新捕获/提案，并引用冲突双方；旧记录不删除。`actor` 和 `evidence` 是追溯字段，不认证账户身份或授权。

## 幂等、增量和兼容

- 同一来源引用和相同正文摘要的重复捕获被拒绝；检测与登记由现有 SQLite 写事务串行化，避免同一数据库的本地并发重复记录。
- 同一 `topic_id` 的不同来源或正文形成独立记录；`knowledge topic` 按时间列出记录，不覆写旧来源或旧决策。
- 新旧知识记录间的关联只按调用者提供的 `relations` 保存；`knowledge conflict` 另通过成对事件保留冲突双方，不自动判断语义矛盾。
- `propose/approve/reject/conflict/publish` 会把当前生命周期快照写回捕获文件元数据头，正文及正文摘要不变；冲突双方各保存对方 ID。该文件可以随项目 Git 文档提交供其他工作区读取；本地 SQLite 的事件历史不会自动同步。
- 新捕获始终从 `CAPTURED`（来源可定位）或 `UNKNOWN`（来源不明）开始，不继承历史批准/否决。
- `knowledge` 表迁移只给旧行增加空 `topic_id`/`title` 并建立索引；旧文件格式、ID、正文摘要和批准行不变。
- GitHub Draft PR/本地工作树同步状态不属于本地知识生命周期状态。本地捕获不能描述为已推送或已进入 GitHub；远端发布应由明确触发的 Git 操作单独报告。

## CLI

```sh
maef knowledge capture --project PROJECT --category decision \
  --source chatgpt --source-ref 'https://chat.example/conversation/…' \
  --topic-id auth-policy --title '认证策略' \
  --relation issue=75 --relation decision=ADR-001 --input decision.md
maef knowledge topic --project PROJECT --topic-id auth-policy
maef knowledge propose --project PROJECT --id KNOW-… --target docs/decisions/ADR-…md
maef knowledge reject --project PROJECT --id KNOW-… --actor user --evidence '可定位的否决来源'
maef knowledge conflict --project PROJECT --id KNOW-… --with-id KNOW-… \
  --actor reviewer --evidence '说明两项候选冲突的记录'
```

`source-ref UNKNOWN` 会保存正文并将其置为 `UNKNOWN`，不能提案或批准。显式 `approve` 仍要求 actor 与 evidence；命令字段不证明真实账号身份。GitHub PR、评审、CI、需求批准、实施授权和验收必须分别按项目规则核验。
