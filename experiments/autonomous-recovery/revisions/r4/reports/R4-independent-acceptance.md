# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## 独立验收报告

独立验证器结果：**PASS（证据完整性）**；操作记录 476 条；全部运行与批准基线 SHA 相符。

此 PASS 仅表示采集证据可核对，不代表六项产品约束均通过。分项状态：

| 场景 | 结果 |
|---|---|
| R4-01 直接写入 | `UNPROTECTED_DIRECT_WRITE` |
| R4-02 Lease/Fencing | `PARTIAL` |
| R4-03 并发 | `PARTIAL` |
| R4-04 幂等 | `PARTIAL` |
| R4-05 过期证据 | `FAIL` |
| R4-06 状态跃迁 | `PARTIAL` |

原始失败/拒绝/状态快照未删除。首次 harness 初始化错误也留存在独立失败运行目录，不计为产品行为。
