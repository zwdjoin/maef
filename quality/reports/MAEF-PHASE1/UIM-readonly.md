# 消费项目兼容性只读核对

日期：2026-12-02。目的仅验证 MAEF 的通用接入/恢复规则能否识别一个项目的现有约束；未向项目仓库写入文件、更新任务、部署模板或创建数据库。

## 观察

- 项目目录：`/workspace/uim`；核对时 Git 分支为 `work`，HEAD `dbd0f3a9b45afa790f18b69b93b5a91707c048c9`，工作区干净。
- 阅读项目 `AGENTS.md`、`PROJECT_STATUS.md`、`HANDOVER.md`、`engineering/task_dag.json` 和一个代表性 YAML 任务。项目已有自己的 M0–M5 任务、依赖和验收状态；示例任务为 `CREATED`、定义 `proposed` 且验收阻塞。不得复制进 MAEF 任务库或提升为 READY。
- 项目规则要求正式任务由 MAEF 调度，并校验任务revision、lease/fencing、独立worktree、允许路径、独立评审和验收收据。当前 MAEF 提供的 Skill、进度账本和单任务状态原语不能证明完整正式调度/验收链已接入。
- 对该项目运行源码版只读 `maef progress recover`，结果为 `NEEDS_REVALIDATION`、账本 `VALID`（revision 2）、正式验收 `UNKNOWN_NOT_INFERRED`、`ready_to_resume=false`。退出码1反映交接/本地快照需复核，不代表已获批准任务存在或不存在；远端PR没有查询。

## 结论

通用Skill能指导Agent复用原任务源、区分提案/阻塞与可执行任务，并在正式约束不满足时保持停止；它不能替代该项目要求的调度、执行权和验收集成。因此本次核对结论是“可识别边界，正式执行兼容性未通过/未验证”。需要项目维护者按其现行授权为正式产品任务放行，并补足/验证真实执行链后，才能开展产品任务。

核对前后 Git 工作区均干净；没有修改消费项目文件、产品代码、状态或验收记录。
