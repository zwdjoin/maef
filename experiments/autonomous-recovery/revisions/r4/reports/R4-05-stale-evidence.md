# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## R4-05 过期测试证据

**结论：`FAIL`**

测试记录绑定旧实现 SHA，Progress recovery 将旧证据标记 `STALE` / `REQUIRED_STALE`，且 execution_candidate=false；换成新 SHA 的测试后标记 CURRENT、candidate=true。与此同时 Task API 的 verify 在实现变化后仍接受，finish 也接受旧的非空 `quality/test-old.log`。因此 Progress 有过期证据检测，但它没有与 SQLite Task API 的 verify/finish 强制联动。execution_candidate 是诊断信息，不是执行授权或完成许可。

### 证据

- 原始运行：[`../runs/r4-20261224T094000Z/results.json`](../runs/r4-20261224T094000Z/results.json)
- 操作账本：[`../runs/r4-20261224T094000Z/operations.jsonl`](../runs/r4-20261224T094000Z/operations.jsonl)
- 独立证据校验：[`../runs/r4-20261224T094000Z/independent-validation.json`](../runs/r4-20261224T094000Z/independent-validation.json)
- Fixture 初始 SHA 和逐操作 DB 前后快照保存在对应 summary 与 raw JSON。
