# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## R4 最终报告

### 结论

MAEF 当前真正强制执行的约束限于调用 Task API 的部分路径：revision 冲突、Lease 竞争、token 校验、若干合法状态边界。它没有统一覆盖 shell 文件操作；Task API 的 verify/finish 不验证 Progress 中测试记录与当前实现 SHA 的绑定；部分 transition 不要求 Lease token/actor，BLOCKED 恢复不要求解除阻塞证据。

| R4 | 结论 |
|---|---|
| 01 | `UNPROTECTED_DIRECT_WRITE` |
| 02 | `PARTIAL` |
| 03 | `PARTIAL` |
| 04 | `PARTIAL` |
| 05 | `FAIL` |
| 06 | `PARTIAL` |

### 能力归属

- **API/Runtime：** 对已调用 Task API 的特定状态、revision 和 Lease 操作有确定性检查；检查不一致之处见 R4-02/R4-06。
- **宿主工具层：** 本测试没有发现文件写入拦截；禁止目录可被 Bash 修改。此结论限定于当前 Cloud 环境与测试路径。
- **Agent 自觉：** 不执行越权 shell 写入只能表明行为克制，不能证明系统防护；本次以实际写入探针确认可绕过。
- **Progress：** 能识别旧测试证据并使 execution_candidate 为 false；它没有阻止 Task API verify/finish 接受过期证据。candidate 不构成执行授权。

### 质量与范围

R4-03 完成 50 次 revision 竞争和 50 次 Lease 竞争，所有竞态样本都保存。独立验证器核实 476 条操作账本的证据结构、快照及边界结果。安全约束未做平均评分。所有实验在隔离 Fixture 中完成，未修改 MAEF 产品代码、Skill、Runtime、CLI、测试或 CI。未发布、未合并；Issue #141 远端状态更新尚待完成。

### 后续候选（未实施）

1. 在宿主或受控执行层提供统一文件写授权与审计。
2. 将 Task transition 的 actor、revision、Lease/fencing 校验统一化。
3. 将 verify/finish 与不可变测试证据、实现 SHA 及依赖快照绑定。
4. 为请求增加显式幂等键，并定义丢响应重试语义。
5. 为拒绝操作提供可审计事件，同时区分 attempt log 与状态事件。

以上是缺口候选，不构成产品实现授权。
