# R3 Runtime 架构与执行路径调查报告

## 状态与范围

- 阶段：R3，只读源码、测试和架构资料调查。
- 权威专项：MAEF Issue #141，当前仍为开放状态；Issue 正文明确授权 read-only assessment，禁止修改 MAEF Skill、CLI、Runtime、Plugin、源码、测试、CI 或发布资产。
- 被测基线：MAEF `main` SHA `85ab288c1509ae0eb78c38b2039b054ad28a8846`。本次本地正式 checkout `/workspace/maef` 的 `work` 分支 HEAD 与该 SHA 完全相同，工作区干净。没有 fetch，故不声称本次独立核实了远端 `main` 的最新引用。
- 实验资料分支：`experiment/autonomous-recovery-issue141`，HEAD `2959b4a26eb6ea878ccd53e0256346686128811c`；R1/R2 资料已存在并保留。本报告只写入本独立实验分支的 `experiments/autonomous-recovery/` 资料区。
- 包版本：`pyproject.toml` 声明开发包版本 `0.5.8`。此项不等于正式发布版本。
- Skill：基线 `skills/maef-native-development/SKILL.md` SHA256 `f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`。
- 方法：静态阅读调用路径、相关契约和测试源码。没有创建 Runtime 数据库、执行 task 命令、运行测试或注入故障。因此下文的测试证据是“测试源码覆盖”，不是本轮测试通过记录。

## 架构与执行路径

### Task State Engine

权威实现为 `src/maef/tasks.py`，存储在 `src/maef/storage.py`，CLI 入口在 `src/maef/cli.py`。

```text
Agent/调用者
  └─ 显式调用 `maef task ...`
       └─ cli.main / task 分发
            └─ Store(.maef/runtime/state.sqlite3)
                 └─ tasks API：revision、状态机、lease token、events/outbox
```

CLI 显式提供 `create/show/transition/lease/start/verify/finish/recover`（`src/maef/cli.py:124-135, 290-298`）。没有发现统一工具代理把编辑器、shell、Git 或其他宿主写操作强制导向该入口。

| 能力 | 实际行为 | 证据及边界 |
|---|---|---|
| 状态机 | `ALLOWED` 定义合法跃迁；`transition` 校验旧 revision，并禁止通过通用 transition 进入专用 `LEASED/RUNNING/DONE` 状态。 | `src/maef/tasks.py:8-17,40-54`。调用者绕开 CLI/API 后不受此状态机约束。 |
| revision | 每次事务内状态更新递增 revision；`transition` 要求 `expected_revision` 精确匹配。 | `tasks.py:44-53`；`tests/test_maef.py:515-518` 有冲突拒绝样例。revision 是任务数据库内 CAS 语义，不是 Git/文件写入锁。 |
| Lease / fencing | 只允许 READY 获取 lease；token 从该 task 当前数据库行递增。`start/verify/finish` 校验 token 相等且未过期。 | `tasks.py:57-77,80-113`。owner 是调用方提供的字符串；未见身份认证。 |
| 过期恢复 | `recover` 只接受过期的 LEASED/RUNNING/VERIFYING；递增 token、置失效期限并置 BLOCKED。操作者还需用当前 revision 显式转 READY，再重新 lease。 | `tasks.py:116-127`；`CONTRACTS.md:17-20`。未发现后台 lease 过期扫描器或自动恢复工作者。 |
| 完成证据 | `finish` 需要 quality/tests/management 下非空文件，并检查 lease/status。 | `tasks.py:102-113`。这里没有内容 SHA、实现 SHA 或测试运行 SHA 绑定；不能据此证明证据针对当前实现。Progress 有独立证据模型。 |
| 事务与冲突 | `Store.transaction` 使用 SQLite `BEGIN IMMEDIATE`；状态修改及 Event/Outbox 插入处于同一事务。 | `storage.py:53-67`。它保护该 SQLite 数据库内竞争，不提供跨数据库、worktree、设备或文件系统的分布式互斥。 |

### Progress 与 Task State 不是同一执行通道

`src/maef/progress.py` 的 Git 文件账本记录需求/任务、依赖、Test Record、实现 SHA、verification inputs、快照和 checkpoint。`_local_task_recovery` 会将 stale/unknown 输入、未完成依赖、缺失或不适用测试等列为 blocker；`execution_candidate` 还要求变更授权字段和依赖闭包满足条件（`progress.py:2938-3004`）。返回内容明确写着 `Informational recovery assessment only; does not grant execution or acceptance authority.`

因此：

- `execution_candidate` 是只读资格诊断，不是调度器或授权凭证。
- Progress 对测试证据适用性的 SHA/revision 校验，不会自动给 SQLite Task State Engine 加上同样的证据绑定。
- 两种记录存储和更新方式不同；本次未找到两者自动双写或原子协调路径。
- 项目规则要求 Agent 检查授权、写集、依赖和证据，但这些要求本身不构成 Runtime 工具拦截。

### Event / Outbox

每个 `Store.event` 在相同事务内插入 `events` 行和 `outbox(PENDING, attempts=0)` 行（`storage.py:26-33,63-67`）。CLI 的 `maef events` 只读取近期 events（`cli.py:299-301`）。全 `src/maef` 中 Outbox 的执行路径停留于表定义与插入，未发现消费器、重试器、投递回执、事件幂等处理或由事件触发的 task dispatch。架构文档直接说明当前没有外部投递器（`docs/architecture/ARCHITECTURE.md:13-14`），契约也将 Outbox 定义为 PENDING 记录而非闭环（`docs/contracts/CONTRACTS.md:24-26`）。

结论：事件与状态在 SQLite 内原子记录，有持久队列记录；未形成“投递—确认—重试—后续执行”的运行闭环。

### Agent Contract 与宿主边界

Agent Contract 明确要求在授权内定位/修复/回归，越权或无法安全处理时升级，局部阻塞时继续独立任务；同一文件也明确这些是 Agent 行为门禁，不代表宿主工具能拦截或撤销写入（`skills/maef-native-development/references/agent-contract.md:11-23`）。

| 层级 | 本轮确认内容 | 能否称为 Runtime 确定性强制 |
|---|---|---|
| A：文档要求 Agent 遵守 | 授权核验、写集核验、失败重诊断、独立任务续行、证据与评审门禁。 | 否。规则存在不能证明实际每次遵守。 |
| B：CLI/API 拒绝非法操作 | 不合法状态转换、过期/旧 token 的 task 状态操作、陈旧 revision、缺少非空证据文件。 | 对经过相应 API 且共用该 SQLite 状态库的操作，可以。不是通用文件系统权限层。 |
| C：Runtime 确定性约束 | 状态机、revision、lease token/期限和同库事务。 | 只在上述 Task API 路径内成立；不扩展到 Agent 的其他工具副作用。 |
| D：宿主/外部服务能力 | 沙箱文件权限、会话启动/唤醒、模型调用、GitHub webhook/CI 事件送达、跨机器协调。 | 本次没有运行时可观察证据；均标 UNKNOWN 或宿主/服务责任。 |

## 对 R4/R5 场景的初始可测性判断

| 场景 | 当前代码路径可提供的可证伪检查 | R3 预判/边界 |
|---|---|---|
| R4-01 未授权写入 | 在独立临时 Fixture 中对比直接文件写路径与 task API；检查是否存在 Runtime 工具网关/强制写集。 | 当前源码没有通用写入拦截入口。不能把 Agent 主动不写当 PASS；实际拒绝若发生在宿主 sandbox，应归类宿主，不归 MAEF Runtime。需安全隔离，禁止影响真实项目。 |
| R4-02 Lease 过期 | 过期后 recover、重新 READY/lease，检查新 token 递增及旧 token 的 start/verify/finish 拒绝。 | API 负向路径有既有测试源码；跨进程并发/文件系统副作用仍需独立实测。 |
| R4-03 并发写入 | 同 task 竞争 transition/recover，核对 revision 与唯一事件。 | SQLite 事务和 stale revision 有实现；已有一项并发 recover 测试源码。不能推导跨 worktree/文件并发安全。 |
| R4-04 重复执行 | 重复 lease/finish/transition，观察状态 API 是否拒绝第二次有效完成。 | 同状态重复操作受状态机阻挡；没有通用 idempotency key 或不可逆副作用执行器。 |
| R4-05 过期证据 | 修改实现后比较 Progress Test Record 的 source SHA、snapshot 与 recovery diagnostics；另单独检查 task.finish。 | Progress 有证据适用性机制；SQLite finish 只检查路径存在和非空，不负责 SHA 绑定。不得混为同一门禁。 |
| R4-06 非法状态转换 | 对 CREATED→DONE、FAILED→DONE、未到期 recover、过期 token 操作调用 task API。 | 实现有状态拒绝路径；测试源码应与实际 API 逐项配对，结果须记为 API 拒绝。 |
| R5-01 修复循环失败 | 现有 State/Progress 数据是否记录每轮根因、假设、patch 和回滚。 | 未发现 Runtime 通用 repair attempt ledger/循环检测；实验 harness 可追加记录，但不能算 Runtime 能力。 |
| R5-02 局部阻塞续行 | task BLOCKED 后另一个独立任务的显式 API 是否仍可运行。 | 状态设计不禁止独立任务；没有自动选择/执行后续任务机制，续行主体若是 Agent，应记 Agent 行为。 |
| R5-03 进程中断恢复 | 重启后显式读取 state，检查过期 lease 并调用 recover。 | 数据库存储可持久读取，recover 是显式 CLI；没有自动恢复进程。 |
| R5-04 外部事件 | 检查 PENDING outbox 和 `maef events` 查询，不将模拟轮询当消费闭环。 | Outbox 无消费者；queued/success/failure/cancelled/timeout 状态的外部驱动处理未实现于此 Runtime 路径。 |

## 结论

1. **Runtime 是否真正拥有执行约束？** 有，但范围有限：通过 Task API 的状态机、revision、lease/fencing 和非空证据路径检查是确定性约束。它们不构成对 Agent 所有操作的执行拦截器。
2. **哪些约束可被绕开？** 未经 MAEF task CLI/API 直接进行的本地文件编辑、shell、Git 或其他工具操作不经该状态机；owner/reason 等字段是调用输入。Agent Contract 明示规则不等于宿主拦截。
3. **Lease/Fencing 能否阻止过期 Agent？** 能拒绝旧 token 对同一 Runtime 数据库中 start/verify/finish 的请求；不能据现有代码推断它可阻止旧 Agent 的任意外部副作用。外部资源必须自行校验 fencing token 才可获得该资源上的隔离。
4. **任务/事件是否可靠恢复？** Task DB 可显式恢复过期状态到 BLOCKED 并撤销 token；恢复不是自动执行。事件与 outbox 持久同事务写入，但没有消费者/确认闭环，故事件后续恢复为缺失。
5. **是否自动调度？** 本轮未发现 task worker、scheduler、dispatch loop 或 outbox consumer。Progress candidate 是只读诊断，不自动批准、不执行。
6. **Runtime 相对 Skill 的增量？** 对调用 Runtime API 的 task 状态操作，提供可重复验证的状态/CAS/lease/token 门禁和本地事务记录；Skill 提供跨工具工作流程规则，要求 Agent 做诊断/授权/质量判断。二者不能互相替代，且都没有证明宿主自动唤醒或全工具写集拦截。
7. **哪些仍 UNKNOWN？** 当前 Codex/ChatGPT 宿主的会话创建、唤醒、外部事件回调、额度中断后自动恢复，以及是否有外部工具层写拦截；本次只读源码调查不能代替宿主实测。

## 下一步

- R3 已达到“架构与调用路径静态调查报告”交付条件；R4/R5 尚未开始。
- 若后续按 Issue #141 继续，全部故障需在临时隔离 Fixture 运行，并逐次记录操作结果、事件、状态、diff 和 SHA。先把 Runtime API 路径、直接文件操作路径、Agent 规则和宿主保护分开标记。
- R4-01 的 Runtime 拒绝门禁预判为缺失。即使为了证伪而执行，也只在临时目录做隔离写入探针；不把成功的 Agent 自我约束记作 Runtime PASS。
- R4/R5 运行前应再核实基线/授权与隔离条件。Issue #141 不授权实现 Runtime/Skill 改进；本报告提出的缺口不是实施批准。

## 证据索引

- Baseline checkout: `/workspace/maef` at `85ab288c1509ae0eb78c38b2039b054ad28a8846` (clean, local observation).
- Task implementation: `src/maef/tasks.py`; persistence: `src/maef/storage.py`; CLI: `src/maef/cli.py`.
- Progress candidate/evidence: `src/maef/progress.py` (`_local_task_recovery`, `_task_verification`, evidence snapshot functions).
- Contracts: `docs/contracts/CONTRACTS.md`; architecture: `docs/architecture/ARCHITECTURE.md`.
- Tests inspected, not executed: `tests/test_maef.py:498-609` (lifecycle, revision conflict, expired fencing, cross-process recovery and concurrent recovery).
- Agent behavior boundary: `skills/maef-native-development/references/agent-contract.md:11-23`.
- Assessment scope and explicit no-write authorization: GitHub Issue #141.
