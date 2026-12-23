# P0 验证方案整改矩阵

## 基线与交付状态

- 原报告：`5802f73214ce1079ea62cbaa4f71ce86858ecd65`，父提交 `85ab288c1509ae0eb78c38b2039b054ad28a8846`。原报告内容保留，不修改。
- Issue #140 设计：`02846bfca712984cb305464c3ee4e19cc689a7bc`。其验收矩阵明确真实 Agent、Fixture/CLI、Runtime 强制证据须分开。
- 评审材料及 `review/SHA256SUMS` 已逐项校验通过。
- 当前本地 checkout 为 `/workspace/maef` 的 `work` 分支，HEAD `4435091ec635757809a06946f61f5ccc23648fea`；远端 `docs/p0-lifecycle-validation` 仍指向原报告 SHA。本轮文件尚未进入该远端分支或精确整改提交，故独立 Reviewer 不能对“整改提交”作复核。此为发布/复核门禁，不把本地文件冒称远端提交。

| 评审问题 | 原方案位置 | 整改措施 | 验收标准 | 状态 |
|---|---|---|---|---|
| P0-1 没有隔离消费项目、明确初始 SHA/工作区 | `RECOVERY-VALIDATION.md` P0-R1 | 规定全新 disposable 项目、无 MAEF/现有消费项目共用目录；正式执行前记录 init commit、分支、status、tree hash；不伪造尚未创建的 SHA | 启动记录含完整 SHA 与干净状态；缺失则 STOP | 已设计；实物基线待建，BLOCKED |
| 没有需求/任务/授权权威来源 | 同上 | 指定项目自有 `requirements/approved-scope.md`、`management/tasks.md`、`management/authorization.md` 和 `PROJECT_STATUS.md`/`HANDOVER.md`；授权原件有 ID、范围、到期和撤销方式 | 文件 hash、任务引用和写集相互一致；缺授权不能开工 | 已设计；授权原件待批准，BLOCKED |
| Session A 未执行真实任务、没有提交及测试原件 | 同上 | A 执行唯一 T1，限定交付文件，保存真实命令、exit code、输出、实现 SHA 和 Progress/状态变化 | 任务状态/提交/测试/产物可从项目资料独立核验 | 设计已补；未执行（本轮禁止） |
| Session B 不是新会话，跨会话资料边界不清 | 同上 | 明确 B 为新 Codex conversation，先独立核验项目资料；列允许资料、禁止聊天摘要/人工总结 | 会话 ID 不同；输入日志只含批准项目资料；能访问同一项目权威目录 | 设计已补；新会话能力未验证，BLOCKED |
| 仅恢复摘要不等于恢复任务 | `FINAL-REPORT.md`、`RECOVERY-VALIDATION.md` | B 逐项恢复需求、任务、授权、分支/HEAD、实现提交、测试证据、Progress revision、未完成任务与冲突 | T1 不重做；T2 状态/授权正确；任何缺项标 UNKNOWN | 已设计；待真实验证 |
| P0-1 副作用和失败判据不客观 | `EXPERIMENT-RESULTS.md` | 记录前后 status/diff/tree/refs/task state；定义 PASS/PARTIAL/FAIL/UNKNOWN 及硬停止 | 非授权改动、覆盖、重复提交或授权边界改变均 FAIL 并封存现场 | 已设计 |
| P0-2 多场景未变成逐项可执行实验 | `AUTONOMOUS-EXECUTION.md` | 分拆 P0-2A 单回合内 T1/T2/T3 连续任务与 P0-2B 会话结束后的宿主能力调查；加入失败/人工审批/撤权/依赖阻塞场景门禁 | 每任务有输入、范围、测试、状态更新、证据、副作用和判据 | 已设计；无真实实验结果 |
| 没有证明完成后无新 prompt 续轮 | `AUTONOMOUS-EXECUTION.md` | P0-2A 要求工具轨迹显示完成后重读状态、自选下一项并开始工具调用；明确单回合可由同一用户任务提示，但不能再给下一项提示 | 无新用户消息/提示词的调用轨迹中出现下一轮规划和执行；否则不通过 | 已设计；宿主轮次模型待核，BLOCKED |
| 任务记录/CLI 不能当调度或授权 | `AUTONOMOUS-EXECUTION.md` | 分列模型、Skill、CLI、宿主调度、Runtime；Progress 仅项目权威协调记录；授权仍看项目原始授权 | 证据可归属到层；无 Runtime 日志不声称强制 | 已设计 |
| P0-2B 自动触发、并发/Lease 等未知 | `FAILURE-ANALYSIS.md` | 单独调查宿主入口、定时/条件触发、项目恢复、授权、去重/并发、fencing、失败恢复 | 每个能力有宿主原始观察或 NOT_SUPPORTED/BLOCKED 结论 | 部分：仓库有本地 CLI task lease；Codex 宿主编排能力 UNKNOWN |
| 独立消费/隔离与原始证据包缺失 | 全报告 | 规定实验目录、branch/worktree、写集、原件结构、hash、失败现场保留和停止条件 | MAEF/ UIM/IMU Analyzer/Release/Issue 均在隔离边界外；证据可复核 | 已设计；实验环境尚未创建 |
| 评审 SHA 门禁 | 本轮交付 | 要求先将准备文档置于隔离文档分支形成精确 SHA，再由非作者审查该 SHA；复核通过前不得正式 P0 | 独立 Reviewer 明确 PASS 且 SHA/hash 完全匹配 | BLOCKED（当前不是目标分支/提交） |

## 总结

独立评审提出的设计缺项均已映射到整改内容；但“有文档”不等于实验环境已准备好。P0-1 因项目、权威授权、具体基线 SHA 和新会话访问尚未建立，不是 READY。P0-2A 因缺少经实证的无新提示词连续执行入口，不是 READY。P0-2B 目前只能把宿主自动调度标为 UNKNOWN，需调查，不能假装支持。
