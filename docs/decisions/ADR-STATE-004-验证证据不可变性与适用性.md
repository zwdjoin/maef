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
| 记录不可读、格式错误或来源无法核实（恢复时派生） | `UNKNOWN` | 不能证明声明可信或完整；不允许调用方将其写入新快照 |

空数组与字段缺失不得归一化。格式错误仍由记录检查报告；恢复时相应适用性不得默认为当前。`NOT_DECLARED` 和 `UNKNOWN` 的任务/证据适用性为 `UNKNOWN_NEEDS_REVIEW`。`DECLARED_EMPTY` 只表示没有外部输入声明，不替代实现提交、测试结果和代码变化检查。

### 2. 单调验证修订

修订号只跟踪证据适用性基准：任务标题、需求关联、依赖、实现提交和 `verification_inputs`。`required_tests` 是测试记录关联，不纳入基准，避免测试执行后补关联时使新证据立即失效。

Task Record 增加由 MAEF 写入路径维护的 `verification_revision` 非负整数，作为证据适用性相关任务内容的单调修订号。新任务从 0 开始；v1/v2/v3 旧任务缺字段时读取为 legacy 修订 0，不改写其历史文件。通过受支持写入命令改变以下验证基准时，修订号递增且不得回退：任务标题、需求关联、依赖、实现提交、`verification_inputs` 的存在状态或内容。仅阶段、负责人、运行标识、允许写入路径或测试关联变化不递增该号。

验证基准由任务标题、需求关联、依赖、实现提交及`verification_inputs`声明构成；`required_tests`仅关联测试记录，不纳入此基准，避免测试记录后补写任务关联时令刚生成的证据立即失效。写入命令在现有本地锁内读取当前权威记录、比较当前值与候选值，并由工具覆盖调用方提交的计数：新任务从0开始；验证基准未变则保留当前号，变化则当前号加1。v1 保留旧 history；v2/v3 保留现有当前状态布局。此保证限于 MAEF 支持的写入路径；手工编辑、直接改文件或跨 worktree/设备并发不受保护。没有修订历史的旧记录按当前已读内容建立新的 legacy 基线，不能声称证明了功能上线前从未发生过修改。新测试只绑定此后实际读取的当前记录。

### 3. 不可变 Test Record 快照

每条通过受支持写入命令新建且已执行的 PASS/FAIL Test Record 都包含 `test_contract_version: 1` 和 create-only 的 `evidence_snapshot`。`NOT_RUN` 不代表发生过测试执行，因此不生成执行快照。快照只允许记录从有效 Task Record 推导的 `NOT_DECLARED`、`DECLARED_EMPTY` 或 `DECLARED`；若对象不可读、结构无效或不能确认来源，测试记录写入失败，恢复侧给出 `UNKNOWN`，不得保存一个由调用方提供的 UNKNOWN 快照。完整结构为：

- 顶层 `schema_version: 1`、`source_commit`（必须等于 Test Record 的 `commit`）及 `tasks` 映射。
- 每个 task 项包含 task ID、`task_revision`（v3 的实际任务文件 revision；v1/v2 的 `ledger_revision` 与该 task 规范化内容 SHA-256 的 legacy 引用）、`verification_revision`、当时的`implementation_commit`、`verification_inputs_state`、`verification_inputs`（NOT_DECLARED 为 null，显式空声明为 `[]`）、`verification_inputs_sha256`、`verification_basis`、`verification_basis_sha256` 及 `dependencies` 映射。
- `dependencies` 保存该测试关联任务在账本依赖 DAG 中的完整传递上游集合；每项记录当时的 task revision token、verification revision、实现提交、基准摘要及其直接上游 ID。这仅绑定账本显式声明的任务依赖，不声称是完整代码依赖图。
- `verification_basis`含摘要所需的规范化字段；`verification_basis_sha256`按固定 JSON 编码对 title、change_ids、dependencies、implementation_commit 及输入声明状态/内容计算；required_tests是测试关联而非被测范围，不纳入摘要；阶段、owner、run_id、allowed_paths也不在摘要内。
- `test_contract_version`等于 MAEF 当前受支持的整数常量`1`；新记录只能由工具写入当前值。恢复能识别但已知不兼容的历史版本时判`STALE`；不认识的版本或版本字段不可读时判`UNKNOWN_NEEDS_REVIEW`。
- 外层 Test Record 的 `commit` 是实际测试所用代码提交的权威字段；快照中的 `source_commit` 必须与其相同，并且测试记录时须等于每个关联任务当时的非空`implementation_commit`。不匹配则拒绝新记录；历史不匹配证据为`STALE`。

已有 Test Record 的 `result`、被测 `commit`、artifact 引用和内容保持不变。历史记录缺快照时不合成快照；原始 PASS 仍是 PASS，但适用性为 `UNKNOWN_NEEDS_REVIEW`。同一测试重新执行必须使用新的 Test ID，旧记录不可替换。

测试记录入口在保存时从当前权威任务记录及其完整传递依赖闭包生成快照，拒绝输入方提供或覆盖 `evidence_snapshot`。v3 保存到现有独立 Test Record；v1/v2 在现有完整快照中添加字段，不改变其显式迁移要求。`verification_inputs: []` 是向后兼容的新增合法值；所有 schema 的读取及写入校验统一允许空数组，字段缺失仍保持 NOT_DECLARED。旧记录不会被重写。

### 4. 恢复时的适用性

- Test Record 的 PASS/FAIL/NOT_RUN 是原始执行事实；`CURRENT`、`STALE`、`UNKNOWN_NEEDS_REVIEW`、`NEEDS_REVALIDATION` 是派生适用性，二者不得混写。
- 适用性按以下确定顺序判定：记录/快照/契约字段不可读、未知契约版本、Git差异或依赖不可读、快照缺失 → `UNKNOWN_NEEDS_REVIEW`；已知不兼容契约版本、Test Record commit不等于source_commit、当前任务实现提交不同于快照source_commit、验证修订变化、任一传递上游的修订/实现/基准变化、依赖图变化，或测试提交到HEAD/工作区的变化命中快照输入 → `STALE`；输入状态为 `NOT_DECLARED` 或恢复侧派生为 `UNKNOWN` → `UNKNOWN_NEEDS_REVIEW`；输入为 `DECLARED_EMPTY` 或 `DECLARED` 且前述条件均未命中 → `CURRENT`。
- 验证修订变化使旧证据保持 `STALE`；后续将声明改回原值也不能使旧修订 PASS 重新有效。task 普通阶段更新不改变验证修订，不造成循环要求重跑。
- 明确空声明与未声明不同；`DECLARED_EMPTY` 允许新记录但不把 Git 不可读解释为无变化。
- 无关文档变化按被测证据快照中的声明范围判断，不自动使所有测试失效；声明完整性未经项目维护者确认时，不得把该派生状态视为需求或产品验收。
- 测试契约版本变化、当前任务实现提交变化、任一已记录传递上游任务修订/实现/基准变化或依赖图变化时，相关证据为 `STALE`；依赖记录/对象无法读取时为 `UNKNOWN_NEEDS_REVIEW`。现有依赖 DAG 只传播明确 task dependency，不提供代码级依赖分析。
- 历史 PASS 不改成 FAIL。证据失效只改变适用性状态，并要求复核/重新运行。

### 5. 兼容与迁移

- v1/v2/v3 继续读取；v1/v2 的新写入通过现有 `progress record` 维护单调 `verification_revision` 并为新增 Test Record 生成快照。v3 继续使用 `task-record`、`test-record`。
- 旧任务可缺少 `verification_revision`；读取时按 legacy 0 解释。旧测试记录缺快照时保持 UNKNOWN，不批量回写，不伪造执行时状态。
- 显式迁移到 v3 沿用 ADR-STATE-003 的备份、校验与回退规则；本 ADR 不自动迁移任何消费项目。
- 若历史任务缺少输入声明，不能因格式兼容而推定声明为空；需项目维护者显式复核/补充后再运行新测试。

## 影响、风险与未覆盖保证

#### 评审补充：传递依赖传播

证据快照中的 `dependencies` 保存该测试关联任务在账本依赖 DAG 中的完整传递上游集合，并为每个上游保存其当时的直接上游 ID。任一传递上游的验证修订、实现提交或验证基准发生变化，关联证据均为 `STALE`。依赖图变化本身也使旧证据 `STALE`，但不得使账本结构检查失败。该规则只覆盖账本显式声明的依赖关系，不推断代码级依赖。

此决策在现有任务和测试文件中增加少量可选/生成字段，不新增平行状态权威。历史测试会更常见地显示待复核，旧 PASS 不会因此被判为失败。`verification_revision` 的单调性由 MAEF 受支持写入路径保证；手工编辑账本或跨 worktree/设备的并发写入不属于该保证范围，现有 Git 审查和本地锁边界保持不变。MAEF 不执行记录的测试命令，也不证明 Agent 的测试陈述真实；artifact 只提供可检查的结果文件摘要，不等同于远程签名或身份认证。

## 验收

实现须覆盖用户列出的 16 类场景，至少证明：缺少声明不 CURRENT；空声明可区分；改变输入声明后旧 PASS 不可复活；新测试快照不可覆盖；历史 PASS 原样保留；无关文档不致所有测试失效；v1/v2/v3 可读且重复恢复确定；历史无快照和缺失 Git 对象不被补造为可信证据。
