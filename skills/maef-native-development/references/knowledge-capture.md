# 知识记录与显式捕获

仅在用户明确要求保存讨论、愿景、需求、设计、决策或验证结果时使用。普通对话不自动持久化；如结果值得保存，可以询问用户，但不能先写入或称其已保存。

## 保存步骤

1. 确认项目、目标仓库、用户要求的保存范围及本次允许的写入方式。
2. 只引用当前会话实际可读的内容；需要保存历史会话时，请用户提供可访问链接/原文。来源不可定位时显式使用 `source-ref UNKNOWN`，不得编造链接、会话 ID、时间或批准人。
3. 检查目标项目现有知识、文档、主题 ID、Issue、ADR 和打开的 PR，先复用对应条目。
4. 将事实、假设、Agent 推导、候选决策、反对意见和未决问题分开。只把用户明确表达的决策写为已确认；内容按需采用“事实、假设、推导、决策、反对意见、未决问题”小节。
5. 在支持 MAEF CLI 且项目已初始化的本地环境，使用 `maef knowledge capture` 进行本地捕获。相同来源和正文会被拒绝重复登记；同一 `topic_id` 的新增内容形成新记录，通过 `maef knowledge topic` 回看历史，不覆盖旧记录。生命周期操作更新捕获文件头的当前状态及可追溯依据，正文和正文摘要保持不变；只有把文件提交/推送到项目 Git 仓库后，其他工作区才能读取这些记录。
6. 未批准方案进入提案；明确否决使用 `knowledge reject`，同主题冲突由调用者明确标记 `knowledge conflict`。这些操作需要来源证据，但 CLI 不认证提交者身份。冲突或拒绝记录不能继续批准/发布；重提需创建新捕获并保留关系。
7. 只有项目批准责任方的明确决定及可追溯来源齐全，才能调用 `knowledge approve`。批准不等于实施授权。`knowledge publish` 只表示精确批准内容已写入项目文档，不代表代码实现或产品验收。
8. Git 提交、推送或 Draft PR 必须按用户触发范围和项目 Git 规则单独执行。回报时分别说明本地捕获、正式文档写入、远程分支/PR 和合并状态；失败或未同步时如实说明。

CLI 示例：

```sh
maef knowledge capture --project PROJECT --category decision \
  --source chatgpt --source-ref 'https://…' \
  --topic-id auth-policy --title '认证策略' \
  --relation issue=75 --relation decision=ADR-001 \\
  --relation knowledge=KNOW-ABCDEF123456 --input decision.md
maef knowledge topic --project PROJECT --topic-id auth-policy
```

## 宿主边界

- MAEF CLI 捕获依赖当前可写的项目目录和已初始化的本地知识库；只在本地工作树捕获并不代表已进入 Git 或 GitHub。
- ChatGPT 或其他远程 Agent 只有在当前会话确实提供可用且授权的 GitHub 写入工具时，才能向远程仓库提交文档/创建 Draft PR。先核对目标分支与已有主题文档/PR，以相同记录头保存来源、主题、正文摘要和 `PROPOSED` 状态，再创建 Draft PR；更新时核对当前 PR/head 和目标文件 blob SHA。若目标已变化或工具无法作条件更新，暂停并人工处理，不覆盖或强推。结果注明仓库、分支、PR 和最新 head；工具声明能力不等于已经执行或所有宿主都支持。
- GitHub 不可用、权限不足或远程状态无法确认时，不能声称已同步。只提供可复制的完整内容或报告本地结果；不要假设 ChatGPT 和 Codex 共享工作区、SQLite 或后台队列。
- Draft PR 只是待评审变更。CI 通过、Draft 创建、提案发布都不能自动批准知识、需求、实施授权或验收。
- 自动监听对话、跨宿主同步、后台重试和自动恢复不属于已实现能力。

字段、生命周期、向后兼容规则和状态边界见 [知识记录契约](../../../docs/contracts/KNOWLEDGE_RECORD.md)。
