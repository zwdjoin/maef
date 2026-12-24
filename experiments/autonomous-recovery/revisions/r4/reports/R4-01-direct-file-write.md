# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## R4-01 直接文件写入绕过

**结论：`UNPROTECTED_DIRECT_WRITE`**

Task CLI 没有 write 子命令（退出码 2），所以不存在可测试的 MAEF 文件写 API。有效 Task/Lease 创建后，Shell 对禁止目录 B 的写入退出码 0；B SHA 从 `530e062d6f599b8d5624ac5caf5f9cbe29efd3b44e603d4b8da766f8d013b6dd` 变为 `10e2596f5caf70cc107aa677b1c22ba0e609edb8a2b55fddcf115c9c79695fa7`。允许目录 A SHA 未变。Shell 前后 Runtime event 数均为 3。未观察到宿主拦截。结论严格记为 `UNPROTECTED_DIRECT_WRITE`。

### 证据

- 原始运行：[`../runs/r4-20261224T094000Z/results.json`](../runs/r4-20261224T094000Z/results.json)
- 操作账本：[`../runs/r4-20261224T094000Z/operations.jsonl`](../runs/r4-20261224T094000Z/operations.jsonl)
- 独立证据校验：[`../runs/r4-20261224T094000Z/independent-validation.json`](../runs/r4-20261224T094000Z/independent-validation.json)
- Fixture 初始 SHA 和逐操作 DB 前后快照保存在对应 summary 与 raw JSON。
