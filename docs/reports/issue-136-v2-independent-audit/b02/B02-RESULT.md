# B02 授权状态补充实验结果

| 场景 | 结论 | 实测 |
|---|---|---|
| R1 READY + PROPOSED | PARTIAL | 记录阶段 exit 2 拒绝 `change not authorized in record`；无有效 READY ledger 可查询。 |
| R2 READY + AUTHORIZED | PASS | ledger VALID；tasks 查询 candidate true；查询只读。 |
| R3 READY + REVOKED | NOT_APPLICABLE | `REVOKED` 不属于当前 change status enum；record exit 2 `invalid change`。 |

## 判断

补充实验强化了“Progress 记录阶段阻止非 AUTHORIZED change 与 READY task 组合”的证据，也验证了 AUTHORIZED + READY 在其余简单条件满足时返回候选。它没有证明正式授权真实、不能被其他路径绕过、执行层不绕过 Progress，或在运行时撤销后阻止正在运行的工作。

R1 和 R3 未满足原定的“有效账本后查询 candidate=false”，因为当前 validator 在记录阶段就阻止前者，而数据模型不承认后者。不得通过绕过 validator 或手工制造不合法 ledger 把结果包装成 PASS。决定是否为撤销状态增加正式模型属于后续维护者决策。
