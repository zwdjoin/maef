# MAEF Issue #136 — V2-A 最终报告

执行结论：**本轮 V2-A 确定性 Progress 检查场景均 PASS；结论严格限于指定源码版本和隔离 fixture。**

验证基线：源码 `756d72cb667af8b8c357be159cb9547ddbd0392e`；工作分支 `test/issue-136-v1-host-validation`。本轮不含产品代码变更。

## 八项结论

| 能力 | 结论 | 证据/边界 |
|---|---|---|
| Progress 账本确定性校验 | **PASS** | 合法账本 VALID；缺失/损坏输入产生明确 NO_LEDGER/ERROR/MALFORMED；153 项 Progress 模块测试通过。`check` 只验证记录一致性，验收状态为 NOT_ASSESSED。 |
| 任务依赖判断 | **PASS** | 未完成依赖 task candidate=false，独立任务保持候选；代码与 CLI fixture、既有测试均覆盖。 |
| 授权状态引用判断 | **PASS** | 对记录中的 PROPOSED/AUTHORIZED 状态执行确定性比较；不证明授权主体真实性或授权记录可信来源。 |
| 验证输入状态判断 | **PASS** | 有实现提交时未声明输入为 UNKNOWN_NEEDS_REVIEW/阻塞；显式空列表与缺字段区分。 |
| 测试证据状态判断 | **PASS** | CLI fixture 验证 NOT_RUN/FAIL 阻塞、PASS/current 可解除该 blocker；缺失引用、STALE/UNKNOWN 阻塞由已运行的 Progress 回归测试覆盖。未执行记录中的命令，不证明测试结果真实性。 |
| 只读查询能力 | **PASS** | B01–B09 manifests 前后 hash/Git status 对照；无账本/损坏账本未被悄悄修复。 |
| 拒绝操作原子性 | **PASS** | B09 stale revision 拒绝 exit 2；ledger SHA 前后完全相同，revision 维持 1。只覆盖该拒绝路径。 |
| 显式重新查询能力 | **PASS** | B10 人工显式 record 后再次执行 tasks，读到 revision 2/READY/true；只证明显式重查。自动调度/后台唤醒 **NOT APPLICABLE / 未验证**。 |

## 验证范围与测试

- B01–B10 全部执行；B06 对七种阶段逐项验证；B08 拆五项；B09 检查拒绝原子性；B10 明确限定显式查询。
- Venv 从指定源码 worktree 安装 `maef-core 0.5.7`；`direct_url.json` 指向 `/tmp/maef-v2-source`，该 worktree HEAD 与要求 SHA 相同。
- Progress 专项回归：14/14 PASS；完整 `test_progress.py`：153 tests / 34.558s / OK。完整原始测试输出在 `logs/regression-full-progress.log`。
- 真实宿主 C 层闭环、本地 GATE/Runner/Lease/fencing 执行强制、授权真实性、正式产品验收、MAEF 全仓测试套件：**NOT APPLICABLE 或未验证**，不是 PASS。
- `execution_candidate` 始终是 Progress 提供的只读信息性候选，不是授权或执行许可。

## 最终判断

V2-A 证实 MAEF 0.5.7 的 Progress 账本具有所测定的确定性结构/任务本地诊断能力；没有证明 MAEF 自主发现产品工作、自动批准授权、持续执行产品任务、后台调度或形成完整交付闭环。无产品缺陷修改。异常现场保留和副作用核查见 `SIDE-EFFECT-REPORT.md`；原始命令、输入和输出均在本目录归档。
