# ChatGPT / Codex 双项目交接协议

## ChatGPT 在 UIM

1. 读取 `CONTEXT.md`、`PROJECT_STATUS.md`、`HANDOVER.md` 与相关 SPEC/ADR 的当前版本，并检查当前分支/脏树、相关开发分支、活跃 worktree、未推送提交和 PR。不得仅据 `main` 判断整体开发进度；代码未定位时先检查其他工作目录/设备和同步差异。
2. 讨论形成的增量先通过 `maef session archive` 和 `maef knowledge capture` 保存，标注原始聊天引用或可追溯来源。
3. 对需求/架构的新建议只进入提案；用户批准前不得覆盖已有 SPEC 或宣告 Gate 通过。
4. 为 Codex 生成明确的任务边界、允许写入路径、验收标准、未决问题。

## Codex 在 UIM

1. 检查 git status、相关分支、活跃 worktree、未推送提交、PR 与最近交接，再读取相关文档和授权任务。找不到实现时先排查设备/目录/同步差异；已完成未合并成果优先恢复、评审和集成，不重复实现。
2. 根据任务选择 Simple/Standard/Strict，使用原生子 Agent（如果可用），否则单 Agent，拒绝假装已委派。
3. 仅修改授权范围；运行局部/全量测试，保存证据；写清已执行与未执行。
4. 输出 commit SHA、实际开发分支与 worktree 路径、推送/PR状态、测试证据、授权来源和阻塞事项，并更新不冲突的交接文档。分列主线、实际开发、远程同步及正式验收进度；会话结束前提醒是否留有未推送的重要成果。
5. 发现 MAEF 体系问题，使用 `maef feedback capture` 归档，不在 UIM 内直接修改 MAEF Core。

## Codex 在 MAEF

1. `maef feedback import` 读取 UIM 反馈，转换为 MAEF 待评审需求/任务。
2. 开始MAEF开发前复用本功能/批次已有短期分支；仅独立功能、隔离实验、并行写入或高风险审查需要时新建。主Agent管理集成分支，按冲突风险使用worktree。
3. 修复框架、补充必要的契约/集成测试，形成版本候选；分支切换、推送、PR、合并及清理前后简短告知用户，不将提醒变成额外审批。
4. 在隔离 UIM worktree 验证；正式批准后锁定 MAEF Git commit，更新 UIM 适配文档与验证证据。
5. UIM 正式规范、测试结果和 M0 Gate 的批准与否仍由 UIM 的授权流程决定。

低风险/普通MAEF变更仅在范围获授权、PR最新提交的CI/测试与所需评审通过、仓库规则满足时合并；高风险变更仍按现行批准流程。不得自行修改GitHub保护或自动合并设置；PR状态及Squash差异需实际核实。

## 两个 ChatGPT Project 的会话管理

- UIM 项目负责产品讨论、审计与实施。
- MAEF 项目负责平台架构、框架质量和跨项目复用。
- 不把聊天记录当正式状态；重要成果以 Git 交接为准。
- 每次大型任务开始时只读 4 个入口文件与直接关联的 REQ/SPEC/ADR，不全文扫描所有聊天。
