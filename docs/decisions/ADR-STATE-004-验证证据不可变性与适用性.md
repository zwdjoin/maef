# ADR-STATE-004：验证输入声明与测试证据不可变快照

- 状态：`APPROVED`
- 批准来源：用户本轮“MAEF：验证证据可信性与不可变快照架构优化”明确批准的两项架构决策
- 批准日期：2026-12-07
- 基线：MAEF 0.3.3，`cddf49d56004bd4a4a8d522dfbded2a3fc1361e0`
- 适用范围：MAEF Progress v1/v2/v3 读取与新测试证据记录；不自动迁移消费项目

## 背景

Progress Recovery 审计的 13 个隔离场景发现：缺少 `verification_inputs` 时，即使没有可见变更，v1/v2/v3 任务仍可能得到 `CURRENT`；v2/v3 任务在输入文件变化后缩窄声明，可令原 PASS 再次变为 `REQUIRED_CURRENT`。现有 Test Record 虽按 ID 不可覆盖，但没有绑定执行时任务修订和输入声明。历史探针、命令与原始输出保存在审计分支的 `docs/reports/MAEF_033_HOST_LOADING_AND_VERIFICATION_VALIDITY_AUDIT.md` 及 `quality/reports/maef-033-verification-validity-audit/probe.py`；这些材料不属于本 ADR 所在主线基线，也不作为已实现能力。

## 决策

### 1. 输入声明状态

不增加可由调用方独立填写的状态字段；从同一权威字段 `verification_inputs` 确定性推导：

| 序列化形式 | 派生状态 | 含义 |
| --- | --- | --- |
| 字段缺失 | `NOT_DECLARED` | 从未声明验证输入；不能据此判为 `CURRENT` |
| `[]` | `DECLARED_EMPTY` | 明确声明没有外部验证输入 |
| 非空安全相对路径模式数组 | `DECLARED` | 已声明具体验证输入 |
| 记录不可读、格式错误或来源无法核实 | `UNKNOWN` | 不能证明声明可信或完整 |

空数组与字段缺失不得归一化。格式错误仍由记录检查报告；恢复时相应适用性不得默认为当前。`NOT_DECLARED` 和 `UNKNOWN` 的任务/证据适用性为 `UNKNOWN_NEEDS_REVIEW`。`DECLARED_EMPTY` 只表示没有外部输入声明，不替代实现提交、测试结果和代码变化检查。

### 2. 单调验证修订

Task Record 增加由 MAEF 写入路径维护的 `verification_revision` 非负整数，作为证据适用性相关任务内容的单调修订号。新任务从 0 开始；v1/v2/v3 旧任务缺字段时读取为 legacy 修订 0，不改写其历史文件。通过受支持写入命令改变以下验证基准时，修订号递增且不得回退：任务标题、需求关联、依赖、实现提交、所需测试、`verification_inputs` 的存在状态或内容。仅阶段、负责人、运行标识或允许写入路径等非验证基准字段变化不递增该号。

写入命令根据前一份受信任记录与新值计算修订号，不接受调用方降低或伪造计数。v1 保留旧 history；v2/v3 保留现有当前状态布局。没有修订历史的旧记录不能被补造为“过去从未变更”。

### 3. 不可变 Test Record 快照

每条通过受支持写入命令新建的 Test Record 都包含 `test_contract_version: 1` 和 create-only 的 `evidence_snapshot`。对每个关联任务记录：

- `task_revision`：v3 的实际 Task Record revision；v1/v2 的实际 ledger revision 与任务内容 SHA-256 组成的 legacy 引用，不伪称旧格式原生具有任务级 revision。
- `verification_revision`。
- 派生的 `verification_inputs_state`、精确声明值（未声明时为 null）及包含状态的规范化 SHA-256。
- 证据适用性基准摘要：由标题、需求关联、依赖、实现提交、所需测试和输入声明状态/内容按固定 JSON 编码计算。

已有 Test Record 的 `result`、被测 `commit`、artifact 引用和内容保持不变。历史记录缺快照时不合成快照；原始 PASS 仍是 PASS，但适用性为 `UNKNOWN_NEEDS_REVIEW`。同一测试重新执行必须使用新的 Test ID，旧记录不可替换。

测试记录入口在保存时从当前权威任务记录生成快照，拒绝输入方提供或覆盖 `evidence_snapshot`。v3 保存到现有独立 Test Record；v1/v2 在现有完整快照中添加字段，不改变其显式迁移要求。

### 4. 恢复时的适用性

- Test Record 的 PASS/FAIL/NOT_RUN 是原始执行事实；`CURRENT`、`STALE`、`UNKNOWN_NEEDS_REVIEW`、`NEEDS_REVALIDATION` 是派生适用性，二者不得混写。
- 新证据只有在执行提交仍匹配任务实现、快照版本/验证修订仍匹配、输入声明可确认、且从测试提交到当前 HEAD/工作区的变化不命中**快照中的原始输入模式**时，才可判为 `CURRENT`。
- 验证修订变化使旧证据保持 `STALE`；后续将声明改回原值也不能使旧修订 PASS 重新有效。
- 输入声明缺失或来源不可核实时为 `UNKNOWN_NEEDS_REVIEW`；明确空声明与未声明不同。
- 无关文档变化按被测证据快照中的声明范围判断，不自动使所有测试失效。
- 源提交、测试契约版本或上游依赖发生变化时，相关证据按已知影响标为 `STALE`；若关系或对象无法确认则为 `UNKNOWN_NEEDS_REVIEW`。上游变化沿现有依赖图传播，不引入新数据库或完整代码依赖分析。
- 历史 PASS 不改成 FAIL。证据失效只改变适用性状态，并要求复核/重新运行。

### 5. 兼容与迁移

- v1/v2/v3 继续读取；v1/v2 的新写入通过现有 `progress record` 维护单调 `verification_revision` 并为新增 Test Record 生成快照。v3 继续使用 `task-record`、`test-record`。
- 旧任务可缺少 `verification_revision`；读取时按 legacy 0 解释。旧测试记录缺快照时保持 UNKNOWN，不批量回写，不伪造执行时状态。
- 显式迁移到 v3 沿用 ADR-STATE-003 的备份、校验与回退规则；本 ADR 不自动迁移任何消费项目。
- 若历史任务缺少输入声明，不能因格式兼容而推定声明为空；需项目维护者显式复核/补充后再运行新测试。

## 影响、风险与未覆盖保证

此决策在现有任务和测试文件中增加少量可选/生成字段，不新增平行状态权威。历史测试会更常见地显示待复核，旧 PASS 不会因此被判为失败。`verification_revision` 的单调性由 MAEF 受支持写入路径保证；手工编辑账本或跨 worktree/设备的并发写入不属于该保证范围，现有 Git 审查和本地锁边界保持不变。MAEF 不执行记录的测试命令，也不证明 Agent 的测试陈述真实；artifact 只提供可检查的结果文件摘要，不等同于远程签名或身份认证。

## 验收

实现须覆盖用户列出的 16 类场景，至少证明：缺少声明不 CURRENT；空声明可区分；改变输入声明后旧 PASS 不可复活；新测试快照不可覆盖；历史 PASS 原样保留；无关文档不致所有测试失效；v1/v2/v3 可读且重复恢复确定；历史无快照和缺失 Git 对象不被补造为可信证据。
