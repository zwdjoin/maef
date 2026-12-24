# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## R4-02 Lease 过期与 Fencing

**结论：`PARTIAL`**

Agent A token=1；过期恢复后 Agent B token=3。提前恢复被拒；旧 token 的 start/verify/finish 及旧 revision transition 被拒；新 Agent 的 start/verify/finish 成功。并发 recover 单赢家。拒绝没有匹配 Runtime failure event。已证明过期资格由受测 API 路径拒绝；未证明所有状态写 API 都要求 fencing token，详见 R4-06 的 transition 反例。

### 证据

- 原始运行：[`../runs/r4-20261224T094000Z/results.json`](../runs/r4-20261224T094000Z/results.json)
- 操作账本：[`../runs/r4-20261224T094000Z/operations.jsonl`](../runs/r4-20261224T094000Z/operations.jsonl)
- 独立证据校验：[`../runs/r4-20261224T094000Z/independent-validation.json`](../runs/r4-20261224T094000Z/independent-validation.json)
- Fixture 初始 SHA 和逐操作 DB 前后快照保存在对应 summary 与 raw JSON。
