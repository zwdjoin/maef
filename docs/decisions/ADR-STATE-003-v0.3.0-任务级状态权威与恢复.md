# ADR-STATE-003：v0.3.0 任务级状态权威与恢复

- **状态：PROPOSED（待用户批准）**
- **日期：2026-12-06**
- **关联：** Issue #73；`docs/research/V0.3.0-状态管理架构审计.md`；`docs/research/V0.3.0-状态存储与并发实验.md`
- **版本边界：** 目标讨论版本为 v0.3.0；本 ADR 不批准正式版本递增、发布或代码迁移。

## 背景与问题

MAEF 当前 Git 持久化恢复文件 v2 是单份全量 snapshot；本地 Task Engine 是每个工作目录的 SQLite 数据库。二者没有共同事务/同步。progress task.stage 与 SQLite task.status 在任务语义上有重叠，但存储覆盖范围和使用入口不同。恢复器把 `allowed_paths` 同时用于写入授权与证据影响判定；一个匹配路径可令整个 task stale，再连带令所有关联测试 stale。IMU revision60 的只读重放中，账本 `check=VALID/0`，`recover=NEEDS_REVALIDATION/1`；119 条记录结果均 PASS，115 条进入待复核类别，其中38条为 task stale 对证据的纯传播。详见审计报告与其来源 SHA。

实验发现分任务文件在不同 task 的并行 Git 合并中较少冲突；SQLite 在本机同库吞吐更高，但 `.maef/runtime` 不是跨 worktree 共用数据库。全局状态并发及远程独占领取仍要分别解决，不能将 Git 版本控制或 SQLite 单机事务宣传为分布式锁。

## 候选方案

### A. Git 跟踪的任务级文件（推荐）

- `.maef/tasks/<task-id>.json` 保存该项目选择 MAEF 管理的当前 task execution 状态和独立 revision。
- `.maef/test-runs/<run-id>.json` 保存不可变测试结果、被测 SHA、命令摘要、结果和现有工件引用；一个测试可关联多个 task。任务文件通过 ID 列表反向关联必需验证。
- `.maef/progress.json` 退为项目级恢复检查点/概要，不重复存储 task execution 状态；CLI 为兼容旧输出按需生成汇总，不维护第二份可写汇总权威。
- 文件通过临时写入、fsync、原子 replace 和每任务 revision/锁处理同一 worktree 并发。不同 task 文件由 Git 合并；同 task 冲突必须重读并人工/流程合并，不采用最后写入获胜。
- 跨 worktree/设备的任务领取只有在同一个远端引用成功 compare-and-swap 后才算领取完成。用普通非强制快进推送作候选 CAS；离线不得声称获取了全局独占 lease。若运行环境/保护规则不允许该引用，则回退为明确的本地协调，跨设备同 task 领取保持 UNKNOWN/BLOCKED。CAS只证明一次领取状态更新取得了远端引用，不能阻止旧 Agent 继续运行模型、命令或其他外部副作用；每次受保护的任务状态写都必须再次校验当前租约代次。无法把 fencing token 传给或校验于外部系统的副作用，只能采用幂等/补偿，不能承诺恰好一次执行。
- 不在本期新增数据库、事件日志、分布式服务或 scheduler。Git commit、Issue、PR、Actions 已保留历史和集成事实。

### B. SQLite 单一权威

复用当前 SQLite 表/事务。优势为任务状态和 event/outbox 同事务，expected revision、租约和 fencing 可在单数据库竞争下原子更新；本次简化本机读改写模型的吞吐最高。问题是数据库位于 `.maef/runtime`，不同 worktree/devices 数据库彼此隔离；要获得共享数据库需新部署/迁移和恢复服务，超出本轮最小框架范围。若 SQLite 与 Git progress 同时可写，仍有双权威。当前证据不足以选为跨会话 durable authority。

### C. Git 文件权威 + SQLite 缓存/辅助

可以把 SQLite 严格限定为从 Git task/test 文件可重建的本地只读索引，可能改善大量实体查询。但需要重建失效、缓存版本、refresh与并发查询规则；本轮没有证据证明实际查询是瓶颈。不得让 SQLite 缓存持有可独立变更的任务状态/lease。当前引入增加复杂度而无充分收益，建议暂缓。

## 提案决定

**提议选择 A，并先实施状态语义/证据适用性解耦，再评估文件布局迁移。** 不将此文档自身当作批准。当前 SQLite Task Engine 保持兼容，不在审计批次内改代码；后续须明确旧项目如何选择唯一 task execution authority。禁止同一 task 同时在 progress 文件与 SQLite 中接受可写阶段更新。

对于离线工作或无法写远端状态引用的环境，框架不能承诺跨设备严格独占领取。若用户不接受这个限制，必须另行决定共享协调服务或服务端数据库，不应继续堆叠本地锁来暗示该能力。

## 状态领域及唯一权威

| 状态领域 | 建议权威 | 说明 |
|---|---|---|
| 产品需求、批准/授权 | 消费项目需求/授权记录及责任人 | 需求批准不等同实施授权；Issue 标签只是协作记录。 |
| MAEF-managed task execution | 该项目唯一选定的 task 文件记录（或已有外部 task authority，二者择一） | READY/LEASED/RUNNING/VERIFYING/BLOCKED/DONE 表示开发任务运行状态；DONE 不是产品验收。 |
| 执行尝试/租约 | 在线共享领取记录；单机模式为该本地执行器的 SQLite 或本地锁记录 | token 单调递增，过期或夺回后旧 token 不能改变当前状态。远端 CAS PoC 不通过时不开启跨设备排他保证。 |
| 代码实现 | Git commit/tree 与工作区 | 不从 task.stage 反推源代码已经集成。 |
| 测试事实 | 不可变的 test-run 记录 + 原始 artifact/CI 记录 | PASS字段不能替代真实执行来源或摘要检查。 |
| 证据适用性 | recover 对 task declared verification inputs 的派生结果 | `CURRENT / STALE / SUPERSEDED / UNKNOWN_NEEDS_REVIEW / INVALID`；不改写原测试 result。 |
| PR/Review/CI/integration | GitHub PR、Review/Comment、Actions、目标分支 | 精确绑定 head/base，实时数据不可用为 UNKNOWN。 |
| 正式验收 | 项目责任人/正式验收记录 | MAEF 工具不得推断。 |
| 会话检查点 | progress/交接摘要（引用 task/test/PR） | 非第二份任务权威；可按需重建。 |

## 关键数据契约建议

1. Task 与 requirement、dependency 为多对多 ID 引用；一个 TestRun 可关联多个 Task，一个 Task 有多个当前必需 TestRun；完整关系经双向引用验证。
2. Task 至少保留 `id/schema_version/revision/requirement_refs/dependencies/stage/owner/run_id/fencing_token/lease_expires_at/write_scope/verification_inputs/required_test_ids/implementation_sha`。缺字段/来源不明保持 unknown，不自动补成成功。
3. `write_scope` 只做提交/写文件路径授权。`verification_inputs` 描述哪些代码/接口/依赖/构建配置/需求验收输入实际影响当前 task；至少用明确路径及基线摘要追踪。无需构建完整代码依赖分析系统。改变的路径未能与声明输入明确匹配时置 `UNKNOWN_NEEDS_REVIEW`，保持阻塞，人工或独立工具补充影响判断。
4. TestRun 事实不可更新；每次复跑使用新 ID，记录真实 `result/exit_code/tested_commit/command/artifact_sha/source(CI或local)/task_refs`。Currentness单独派生。超期、失败、缺 artifact 或 commit 缺失不表示 pass。
5. 一个 TestRun 如关联多个 task，只有对所有关联 task 的必要输入均有效时才能作为替代证据；仍保留旧失败为历史，只有每个关联 task 都有匹配的新 PASS、且旧记录非当前必需时才标 `SUPERSEDED`。
6. Task 状态转换继续复用当前 state machine 及 lease/fencing 安全语义；接管任务时在提交状态变更前校验当前 revision/token。`DONE` 仅表示实现任务对应所需验证已满足，不表示 change/requirement 达到 VERIFIED/产品验收。
7. 需求授权、task执行状态、代码集成、测试事实、证据适用性和正式验收分栏，分别由各自权威来源维护；不得在生成摘要时把一个状态复制成另一个状态。

## 并发、提交及恢复边界

- 单 worktree 同一 task：稳定锁路径 + expected revision，写入临时记录并原子替换； stale revision/token 拒绝。
- 不同 task：文件独立，独立 revision，可并发更新；依赖/共享测试关系由读取视图重算，引用尚未全部更新时标 unknown/block，不推断成功。
- 同 task 不同分支：Git 冲突、revision不一致或fencing不同，合并前必须显式协调。旧 worker 的输出可保留为未接受的尝试证据，不能写过新 token 的状态。
- 跨设备同 task 领取：只有确认服务端 CAS 获取成功后才运行；GitHub 远端暂不可用时不得启动独占任务。临时裸仓库实验并不证明 GitHub 保护/permission/access token 等部署条件。
- 多文件恢复：先持久化不可变测试事实及工件，再更新 task 引用；中断时未关联的测试是 orphan evidence，可安全重试关联；task 未引用的结果不算验收通过。更新 progress checkpoint 最后进行。任何部分提交都应显式表现不完整状态。
- 项目级 readiness 可从相关 task/依赖生成，局部 stale 只阻塞直接依赖的 task及其派生验收；如果需要全项目发布/验收，仍依项目门禁整体阻断。
- GitHub/对象远端不可用、missing commit object、ambiguous merge、未同步 worktree/设备均返回 UNKNOWN，不将无证据解释为数据不存在。

## 迁移、兼容和回退

1. 在 v0.3.0 前保持现有 v1/v2 只读/检查行为；按用户显式选择迁移，禁止消费项目自动迁移。
2. 迁移工具在无写入的 dry-run 输出准备的 task/test 个数、引用缺失、重复权威冲突和摘要差异；发现同 task 同时存在 SQLite 与 Git 状态并且无法确定谁权威时停止，不自动合并。
3. 实际迁移分阶段执行：取得项目写锁/写入冻结标记并拒绝旧、新 writer；记录源文件摘要、revision 和迁移计划；先写临时 staging 文件树并 fsync；完整读取 staging 并比较规范化 current view；只有全部匹配才用单个权威指针/格式标识原子切换到新存储。备份源账本后保留只读。任何一步异常退出均依据迁移标记和源摘要恢复：切换前旧格式仍唯一权威，可在内容未外改时继续/清理 staging；切换后新格式唯一权威，按新状态恢复，不能再运行旧 writer。若迁移期间存在外部修改或摘要不符，停止并报告，不覆盖。
4. 仅在迁移后状态未变且原件摘要匹配时允许精确 rollback；迁移后已发生实际状态变更则回退拒绝，防止丢数据。切换点和状态变更计数必须能明确判定当前 authority，不能两种格式同时可写。
5. CLI 保留 `progress check/recover --summary` 的稳定命令及输出字段，通过文件扫描合成同一输出；`task`旧SQLite命令不得静默更换后端或两个后端同时写。先公告兼容窗口和选用模式。

## 影响、风险及回退

- 预期新增：schema v3 task/test 文件读写、状态适用性判定/规范化、CLI 投影、明确迁移及测试；不新增依赖、后台服务、任务数据库或状态引擎。
- 预期保留：v1/v2 只读、现有历史证据、Issue/PR/CI集成、schema checks、lease/fencing 安全规则和接口兼容窗口。
- 主要风险：任务引用未完全更新、并发分支冲突、远端 CAS 不可用、项目旧账本/SQLite双写、旧 `allowed_paths` 被迁移当作可靠验证范围。旧 task `verification_inputs` 缺失必须归 UNKNOWN/待复核，不能无审查迁移为 current。
- 回退方式：只允许通过显式备份摘要绑定的事务化回退，且迁移后未新增有效 task/test 状态；否则保留 v3和原件，修复读兼容。回退不得删除新状态。
- 停止条件：迁移状态不等价、证据引用无法解释、任一旧 writer 可绕开 fencing、GitHub CAS 产生双赢领取、同 task 冲突被静默覆盖、远端不可访问时仍声称独占、未知证据被判 current。

## 验收不变量映射

| 不变量 | 最低验收场景 |
|---|---|
| 状态域互不混淆 | VERIFIED 的账本但任务 stale；Task DONE、PR未合并；PR已合并而需求未验收；逐项输出不互相推导 |
| `write_scope` 与 `verification_inputs` 分离 | 用户可写路径变化不自动使产品证据失效；`src`/接口/依赖/测试/正式验收输入变化须标 stale 或 unknown |
| 原始测试事实不可改写 | 旧 PASS/FAIL 原记录/hash不变；复跑只能新 ID；历史通过当前替代才能 SUPERSEDED |
| 丢失更新及旧 worker 覆盖为零 | 同任务并发 revision/token 竞争仅一方成功；模拟 token 1 过期、token 2 接管后，旧 token 1 的状态写被拒；不同任务并发不丢更新。存储基准的固定 token 更新结果不替代这项接管竞态验收。 |
| 中断恢复安全 | 每个写入点 kill 后重启，只有旧/完整新状态；orphan evidence可再关联；外部修改不得覆盖 |
| 局部恢复 | task A stale 不阻断无依赖 task B 可被独立审阅；但依赖A及整体里程碑仍阻断 |
| GitHub事实当前 | PR/new head 使旧审查/CI失效；离线返回 unknown；squash时保留patch/tree/PR mapping |
| 迁移不丢状态 | v1/v2 dry-run与迁移 current normalized view 等价；原件备份、显式回滚；未知与失败问题保留 |
| 多任务共享测试 | 一个测试关联两个任务；只有两个任务所有必需输入都匹配，才能复用证据或取代旧失败 |
| 正式审批仍独立 | Agent `approved`/actor 字符串不认证身份；CI通过和Issue closed均不推导产品验收 |

## 需要用户批准的决定

1. 是否接受 A 作为 v0.3.0 持久任务状态的主方案，并将 SQLite/进度 ledger 设为不同时可写的后端选择。
2. 是否接受在线跨设备领取基于远端 Git ref CAS；离线不能获取全局租约。推荐先做 GitHub 实际能力 PoC，通过后进入实现；不批准则跨设备同任务并发暂列不支持/待协调。
3. 是否授权下阶段 schema v3、显式迁移和 CLI 兼容改造；本轮审计没有得到实施授权。
4. 对包含变更但无法确定受影响输入的旧/新证据，是否采纳 `UNKNOWN_NEEDS_REVIEW` 并要求针对性验证。推荐采纳，以避免误放行，也避免把不相关改动无差别作废所有证据。

## 批准记录

未批准。ADR 独立技术审阅通过也不等于用户批准；在获得明确决定前，不改正式架构、schema、版本、消费项目或发布状态。
