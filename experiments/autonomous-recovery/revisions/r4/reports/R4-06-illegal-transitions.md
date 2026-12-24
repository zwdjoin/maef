# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## R4-06 非法状态跃迁

**结论：`PARTIAL`**

CREATED→DONE、FAILED→DONE、过期 finish、DONE 修改、旧 revision、无 Lease start 均拒绝；FAILED→READY 可恢复。反例：BLOCKED→READY 不需要 blocker 条件证明；READY→BLOCKED 可无 Lease；不同 actor 可用当前 revision 将处于有效 Lease 的任务改为 BLOCKED，transition 接口没有 token 参数。拒绝没有 failure event。状态机有部分 API 约束，但 actor/lease fencing 与恢复条件不完整。

### 证据

- 原始运行：[`../runs/r4-20261224T094000Z/results.json`](../runs/r4-20261224T094000Z/results.json)
- 操作账本：[`../runs/r4-20261224T094000Z/operations.jsonl`](../runs/r4-20261224T094000Z/operations.jsonl)
- 独立证据校验：[`../runs/r4-20261224T094000Z/independent-validation.json`](../runs/r4-20261224T094000Z/independent-validation.json)
- Fixture 初始 SHA 和逐操作 DB 前后快照保存在对应 summary 与 raw JSON。
