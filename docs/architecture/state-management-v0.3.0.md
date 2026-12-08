# MAEF v0.3.0 状态管理架构：历史设计与实现记录

> **Historical Design / Candidate Architecture — 历史设计知识归档，不是独立的当前架构规范。** 这份文档汇集可在仓库、GitHub Issue/PR、ADR 和实验报告中追溯的材料。当前已批准的范围以 [ADR-STATE-003](../decisions/ADR-STATE-003-v0.3.0-任务级状态权威与恢复.md) 为准；当前接口细节以 [项目进度契约](../contracts/PROJECT_PROGRESS.md) 和最新源码为准。本文不扩大批准范围，也不以历史候选方案替代当前契约。

## 文档元信息

| 字段 | 内容 |
|---|---|
| 文档 ID | `MAEF-HIST-STATE-001`（本归档新增的文档编号，不是历史 ADR 编号） |
| 标题 | MAEF v0.3.0 状态管理架构：历史设计与实现记录 |
| 历史设计版本 | MAEF v0.3.0 状态管理设计；审计开始时 MAEF 包版本为 0.2.3 |
| 主要历史基线 | 审计基线 `e760a89e274a881ca820599bb57a066dc2cb0ce4`；最终 v0.3.0 交付提交 `8d3d1b4b4c671004c9bc34764cc290c68589db5e` |
| 本文整理基线 | MAEF `main` `774ec5aa159e67860b48537a32b1be681b158814`，版本 `0.3.20` |
| 整理日期 | 2026-12-08 |
| 文档状态 | 历史材料汇编；不构成新的架构批准 |
| 批准状态 | 各决策按发生时间分别记录；最终批准范围见 ADR-STATE-003 和 Issue #73 用户决策评论 |
| 关联事项 | [Issue #75](https://github.com/zwdjoin/maef/issues/75)、[Issue #73](https://github.com/zwdjoin/maef/issues/73)、[PR #76](https://github.com/zwdjoin/maef/pull/76)、PR #77–#80 |
| 原始讨论可用性 | 原始聊天正文不在仓库材料中；本文只引用可核查的 Issue、PR、Git、ADR、代码、测试及实验记录，不声称逐字恢复聊天 |

## 1. 阅读方式与证据标签

本文把架构形成过程拆为六类，避免把提出、批准、实现和验收混为一谈：

| 标签 | 含义 |
|---|---|
| **FACT** | 在指定历史材料或代码中直接可见的事实。 |
| **CANDIDATE** | 当时讨论或实验形成的候选，不表示批准。 |
| **APPROVED** | 存在明确的用户批准记录；仅覆盖记录写明的范围。 |
| **IMPLEMENTED** | 指定版本源码中有对应实现，或指定 PR 已合并。 |
| **UNKNOWN** | 缺少足够来源、试验或批准证据。 |
| **SUPERSEDED** | 旧草案或计划已由之后明确决策/实现替代；原记录仍作为历史保留。 |

来源可信度依次采用：已合并的代码/契约/ADR和测试记录、GitHub Issue/PR 的真实内容及状态、审计与实验归档。Issue #73 的用户评论能证明评论中明确写出的批准边界；它不证明缺失的聊天细节。PR 显示合并不等同于消费项目正式验收。

### 历史决策时间线

| 时间/阶段 | 可核对事实 | 状态 |
|---|---|---|
| 审计开始 | 以 MAEF 0.2.3 主线、Issue #73 范围检查源码、IMU Analyzer revision 60 隔离样本，并比较整份 JSON、任务级 JSON 与 SQLite 模型。 | FACT |
| PR #76 审计归档 | 合入源码审计、存储实验、`PROPOSED` ADR、分阶段计划及机器可读实验结果；PR 的 0.2.4 补丁版本更新是当时授权的元数据门禁，不代表 v0.3.0 已发布或架构获批。 | IMPLEMENTED；当时 ADR 仍是 CANDIDATE |
| Issue #73 后续授权 | 用户批准先修状态语义，再按任务级文件和显式迁移/回退实施；远端 CAS、跨设备严格互斥、消费项目迁移等继续排除。 | APPROVED，边界见 [评论 7451420533](https://github.com/zwdjoin/maef/issues/73#issuecomment-7451420533) |
| PR #77 / #78 / #79 | 分别交付状态语义解耦、任务级 JSON/局部恢复、worktree 首次测试记录修复及最终隔离验收。 | IMPLEMENTED |
| ADR 批准与 PR #80 | ADR-STATE-003 按最终评论标为 `APPROVED`；新账本默认 schema v3，兼容旧账本，MAEF 0.2.7→0.3.0；PR #80 Merge Commit `8d3d1b4...`。 | APPROVED + IMPLEMENTED |
| 当前主线核对 | 0.3.20 主线继续保有 v3 进度布局、可选 SQLite Task Engine 和相应恢复逻辑；这不意味着历史审计中的所有未决能力后来均已实现。 | 以当前源码/契约逐项核验，见第 12 节 |

## 2. 背景与原问题

### 2.1 目标

MAEF 原有状态能力分别服务于项目恢复账本和 SQLite Task Engine。审计目标是让任务执行、测试执行事实、测试证据适用性、代码/PR 集成和项目正式验收成为可区分的事实；同时改善大账本整体改写、任务之间无关的 Git 冲突，以及多 Agent/Worktree 下的恢复可见性。目标不是建立一个能证明 Agent 身份、替项目批准需求或自动验收的中心化管理系统。

### 2.2 发现的问题

1. `progress.recover()` 曾把 `allowed_paths`（可写范围）也用作“哪些输入变化会影响测试证据”的依据。权限边界和验证影响范围语义不同，路径命中会把任务标为 stale，再把其关联测试整体标 stale。
2. revision 60 的 IMU Analyzer 隔离重放显示 `progress check` 可返回 `VALID`，而 `progress recover` 返回 `NEEDS_REVALIDATION`。前者检查记录结构/引用；后者检查记录对当前代码是否仍适用。两者并不矛盾。
3. 119 条历史 Test Record 的原始结果均为 `PASS`，其中 115 条被恢复逻辑标记为过期/待复核。过期判定不是测试失败；工具没有重新运行这些测试。
4. progress 的整份 JSON 快照把多任务状态集中写入同一文件：不同 Worktree 编辑不同任务也可能产生同文件 Git 冲突。SQLite Task Engine 的路径则位于每个 Worktree 自己的本地运行目录，事务不会自动提供跨 Worktree 或跨设备共享。
5. 若项目同时把 Progress 与 SQLite 的任务阶段作为可写权威，又没有同步/事务，两个状态源可能分叉。PR/CI 已合并、任务阶段 DONE、测试 PASS 和正式验收也不能互相推导。

典型场景是多个 Agent 分工修改不同功能，主线收到无关文档或证据变化，或会话/Worktree 恢复时需要判断旧测试是否仍对应当前实现。应尽量让无关任务独立变化；真正影响验证输入时必须复核；证据不足时保留 UNKNOWN。

### 2.3 问题因果图

```mermaid
flowchart TD
    A[写入授权 allowed_paths] -->|被复用为| B[证据影响范围]
    C[文档或其他路径变化] --> B
    B --> D[任务标记为 stale]
    D --> E[关联测试被连带标记 stale]
    E --> F[项目恢复要求复核]
    G[Progress 与 SQLite 同时作为可写权威] --> H[状态可能分叉]
    I[PR 合并 / PASS / DONE] -.不能推出.-> J[正式验收通过]
```

该图总结审计发现，不表示每个消费项目都发生了以上全部问题。

## 3. 设计目标、非目标与状态边界

### 3.1 目标

- 写入权限和验证输入影响范围分开表达。
- 不可变保存测试原始结果、执行提交和工件引用；证据适用性在恢复时派生。
- 项目可按任务粒度保存状态与 revision，并对旧账本提供显式、可回退迁移路径。
- 本机同一状态目录内防止陈旧覆盖；跨 Worktree 通过 Git 差异和冲突显式交接。
- 未知证据保持 UNKNOWN；不因 PASS、DONE、PR 合并或 CI 成功自动推导产品验收。
- 保留已有 SQLite Task Engine 作为可选能力，不引入第二个任务状态权威。

### 3.2 非目标

- 不在 v0.3.0 增加远端 CAS 服务、分布式锁、跨设备同一任务严格互斥或 exactly-once Agent 执行保证。
- 不新增第二个 SQLite/任务数据库、后台调度器、Dashboard、完整代码依赖图或签名审批系统。
- 不自动迁移已有项目的 v1/v2 账本，不改变消费项目业务状态、授权或验收。
- 不把 MAEF 结构校验、代码评审或 GitHub CI 伪装成项目维护者批准。

### 3.3 各类状态由谁负责

| 状态/事实 | 权威持有者 | MAEF 可做什么 | 不得推导什么 |
|---|---|---|---|
| 产品需求、业务规则 | 消费项目规则/需求记录及其维护者 | 检查引用和结构，恢复相关文件 | 不能代替项目确认或改变需求状态 |
| 执行任务阶段 | 项目选定的任务权威；MAEF progress 账本可作为协调记录 | 记录/读取任务阶段，检查 revision 和引用 | progress 记录不自动成为 lease、审批或验收凭证 |
| 测试运行事实 | 原始测试运行/CI及项目证据记录 | 保存 PASS/FAIL/NOT_RUN、执行 commit、工件引用 | 不能仅凭记录字段证明命令真实执行或签署者身份 |
| 测试证据适用性 | MAEF `recover` 按测试快照、任务输入和 Git 事实派生 | 输出 CURRENT、STALE、UNKNOWN_NEEDS_REVIEW、SUPERSEDED 等 | 不改写原始 PASS/FAIL |
| 技术评审 | PR 的独立评审/正式 Review 记录 | 关联结论、Head SHA 和讨论 | 技术评审不等于账户审批或产品验收 |
| 代码集成 | Git 对象/目标主线及可访问的 GitHub PR | 验证 ancestry、PR 元数据或其他可核验关系 | Squash 后 head 不一定是 main 祖先；PR MERGED 不代表任务 DONE |
| 正式产品验收 | 消费项目授权主体及验收证据 | 引用/显示未知状态 | 不自动把 PR、CI、DONE 或测试 PASS 推导为验收通过 |

### 3.4 状态模型关系

Progress v3 项目清单中的任务阶段使用 `PLANNED / READY / IN_PROGRESS / VERIFYING / DONE / BLOCKED / CANCELLED`；可选 SQLite Task Engine 是单独的执行状态机，使用 `CREATED / READY / LEASED / RUNNING / VERIFYING / FAILED / BLOCKED / DONE / CANCELLED`。两者不是同一个枚举，也不存在自动双写事务。项目应按自身授权选择权威，避免让两套记录都决定同一个任务的状态。

测试状态还须拆分“原始执行结果”和“当前适用性”：例如原始 `PASS` 可以对应 `STALE` 或 `UNKNOWN_NEEDS_REVIEW`。PR 集成和项目正式验收是独立维度。

## 4. 状态机与转换

以下为 MAEF 0.3.20 源码中 SQLite Task Engine 的合法转换（`src/maef/tasks.py`）。它不是 Progress v3 的任务阶段图，也不定义需求、PR 或正式验收状态。

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> READY
    CREATED --> BLOCKED
    CREATED --> CANCELLED
    READY --> LEASED: lease / token递增
    READY --> BLOCKED
    READY --> CANCELLED
    LEASED --> RUNNING: start / 有效租约
    LEASED --> READY
    LEASED --> BLOCKED
    RUNNING --> VERIFYING: verify / 有效租约
    RUNNING --> FAILED
    RUNNING --> BLOCKED
    VERIFYING --> DONE: finish / 有效租约+证据文件
    VERIFYING --> FAILED
    FAILED --> READY
    FAILED --> CANCELLED
    BLOCKED --> READY
    BLOCKED --> CANCELLED
    DONE --> [*]
    CANCELLED --> [*]
    LEASED --> BLOCKED: 过期恢复并提升fencing token
    RUNNING --> BLOCKED: 过期恢复并提升fencing token
    VERIFYING --> BLOCKED: 过期恢复并提升fencing token
```

不变量：普通状态转换携带 `expected_revision`；`LEASED/RUNNING/DONE` 由专用操作执行；运行/验证/完成要求未过期且匹配的 fencing token；`finish` 需要项目内非空证据文件。当前 `require_lease` 按 task ID 检查 token 和有效期，不接受调用方 owner 字段作为身份认证。`DONE` 是 Task Engine 任务状态，不是消费项目正式验收。

## 5. 存储方案比较与选择过程

### 5.1 候选模型

| 维度 | 整份 JSON 快照（历史 v2 对照） | 每任务 JSON（批准的 v3 方向） | SQLite（隔离实验/既有可选 Task Engine） |
|---|---|---|---|
| 状态组织 | 项目任务集中在一个 ledger | 项目变更/checkpoint 在清单；任务与测试按 ID 分文件，revision 局部维护 | 表结构保存任务、租约、事件、outbox 等 |
| 并发 | 同目录锁可串行写；不同任务修改仍竞争同一文件/可能 Git 冲突 | 不同任务文件可独立写/合并；同任务两分支需冲突和复核 | 同一个数据库事务串行写者；不同 Worktree 默认各自本机文件 |
| 原子性 | 临时文件写入、fsync 后替换；模型未 fsync 父目录 | 单记录文件原子写；清单提交/多文件迁移需协议 | 事务边界由 SQLite commit 管理；实验使用 WAL/`BEGIN IMMEDIATE` |
| 崩溃恢复 | 文件替换前后应是旧/新完整快照（模型试验） | 单文件更新边界明确；迁移依靠备份及 manifest-last | commit 前回滚，commit 后新状态；实验进程中断测试 |
| 查询 | 易于整体读取，增长后每次重写整个结构 | 需读取 manifest/索引及需要的记录；索引不是对象权威 | 查询能力强，适合单库任务生命周期 |
| Git 追踪 | 简单但不相关任务易同文件冲突 | 适合差异审阅与不同任务隔离；同任务仍会冲突 | 本机数据库不适合直接作为 Git 跨设备共享状态 |
| 迁移成本 | 现有历史账本结构 | 需要显式迁移并兼容 v1/v2 | 改变持久权威/运行边界，不纳入此批次 |
| 维护成本 | 最简单，账本扩大时全量序列化 | 文件更多，依赖 manifest、摘要、revision 和恢复规则 | schema/事务/备份维护；不能解决多 worktree 数据共享 |
| 结论 | 兼容保留，不再作为新建项目默认布局 | 通过最终 ADR 批准为 v3 默认布局 | 不作为 v0.3.0 新状态权威；已有 Task Engine 保持可选 |

### 5.2 历史实验数据及边界

审计隔离实验在 macOS 26.6.2 arm64、合成任务更新模型上比较三种存储。任务数为 10/50/100/1000，进程数为 1/4/8，操作为分散任务或单一热点，72 种组合各重复 3 次、每进程 60 次更新，共 216 次配置运行。全部组合保留期望更新数；这是简化模型，不是完整 MAEF CLI 或生产项目基准。

8 个 worker、分散任务、3 次中位数的代表数据：

| 任务数 | 模型 | 更新/秒 | p50 | p95 | 静态持久字节 | JSON 序列化累计估算 |
|---:|---|---:|---:|---:|---:|---:|
| 10 | 整份 JSON | 3,833 | 1.85 ms | 2.63 ms | 3,101 | 1,478,880 B |
| 10 | 每任务 JSON | 4,768 | 1.54 ms | 2.12 ms | 3,050 | 146,400 B |
| 10 | SQLite | 22,330 | 0.058 ms | 0.926 ms | 8,192 | 未测 |
| 100 | 整份 JSON | 2,737 | 2.74 ms | 3.14 ms | 30,891 | 14,827,680 B |
| 100 | 每任务 JSON | 4,818 | 1.53 ms | 1.95 ms | 30,300 | 145,440 B |
| 100 | SQLite | 20,750 | 0.060 ms | 0.854 ms | 36,864 | 未测 |
| 1,000 | 整份 JSON | 576 | 12.71 ms | 18.03 ms | 309,891 | 148,747,680 B |
| 1,000 | 每任务 JSON | 4,525 | 1.57 ms | 2.11 ms | 303,000 | 145,440 B |
| 1,000 | SQLite | 21,400 | 0.052 ms | 0.730 ms | 282,624 | 未测 |

`JSON 序列化累计估算`不是磁盘写入量；SQLite 页面/WAL 写入量未测；静态字节不是总写入放大。实验不包括 MAEF Task Engine 的完整事件/outbox、证据校验、Git/CI 与文件布局，也不说明跨设备性能。原始数据及方法见 [`V0.3.0-状态存储与并发实验.md`](../research/V0.3.0-状态存储与并发实验.md) 和 [`bench-results.json`](../../quality/reports/v0.3.0-state-audit/bench-results.json)。

### 5.3 决策演进

审计阶段形成的候选是“Git 可追溯任务文件作为持久状态权威；SQLite 仅在实测查询需求下作为可重建索引候选”。后续批准把可选 SQLite Task Engine 保留下来，但明确不让同一项目双写两套任务状态，也不新增 SQLite 权威。任务文件的粒度、兼容迁移与本地锁在 ADR 批准后成为当前 v3 实现；SQLite 的本机事务吞吐实验不证明其适合跨 Worktree/设备同步。

## 6. 并发、一致性、租约与 fencing

### 6.1 同一执行权威

一个项目/任务应由其正式项目规则指定的权威管理执行状态。MAEF progress v3 负责 Git 可追溯的项目/任务协调记录；可选 SQLite Task Engine 维护其自身本机任务生命周期。两种数据布局之间没有跨库事务或自动同步。不要把两个存储中相似的 `stage/status` 字段误认为已经建立一致性协议。

### 6.2 多 Agent 和 Worktree

- 同一 `.maef` 目录内，progress 写入在本地锁和 revision 检查下拒绝陈旧覆盖。
- v3 将任务实体分文件；独立任务更容易独立变更和合并，同一任务的并行改动仍需 Git 冲突审查与 revision 核验。
- 不同 Worktree 有独立工作目录/本机运行库。Git 可交付和审查变更，不会自动提供正在执行中的共享任务锁。
- 远端 ref 非快进拒绝被研究为 CAS 候选，但没有获准成为 v0.3.0 的必需机制；不得声称提供跨设备严格互斥。

### 6.3 租约与 fencing

现有 SQLite Task Engine 从 `READY` 领取时创建/更新 lease 并递增 token。每个 start、verify、finish 都校验当前 token 与有效期；旧/过期 token 被拒绝。该字段不是身份认证。租约过期恢复将 token 再递增并把 `LEASED / RUNNING / VERIFYING` 任务置为 `BLOCKED`，新执行者需要显式恢复到 `READY` 再领取。

fencing token 只能保护实际检查该 token 的状态写入边界。它不会自动阻止 Agent 在外部系统中的任意副作用，也不让跨 Worktree 的 SQLite 文件变成共享租约服务。Progress v3 的任务 revision/CAS 与 SQLite lease token 是两个不同机制。

```mermaid
sequenceDiagram
    participant A as Agent A
    participant DB as 同一 SQLite Task Engine
    participant B as Agent B
    A->>DB: READY任务 lease
    DB-->>A: token=1，状态 LEASED
    A->>DB: start/verify，提交 token=1
    Note over DB: lease 到期
    B->>DB: recover expired lease
    DB-->>B: token 提升为 2，任务 BLOCKED
    B->>DB: 显式恢复到 READY 后重新 lease
    DB-->>B: 新租约 token=3
    A->>DB: 使用旧 token=1 写入
    DB-->>A: 拒绝：fencing token 过期
    B->>DB: 使用当前 token 完成获准操作
    DB-->>B: 接受（仍需满足任务转换和证据约束）
```

图中的 token 数字仅说明递增关系；实际值以数据库记录为准。

### 6.4 幂等、写冲突和事务

SQLite Task Engine 在单库 `BEGIN IMMEDIATE` 事务内更新任务/租约和 event/outbox；失败回滚。Progress v3 写入基于当前权威记录、expected revision、原子文件写入和清单摘要。跨库 progress+SQLite 没有原子事务；跨 Worktree 同一任务冲突需人工/项目规则处理，不用“最后写入获胜”。记录/迁移命令不能因重试覆写已有历史测试结果。

## 7. 架构与数据流

```mermaid
flowchart LR
    M[MAEF CLI / Agent 协作] --> P[Progress v3 接口]
    P --> L[项目 manifest / checkpoint]
    P --> T[按任务 ID 的 JSON + revision]
    P --> E[按 ID 的不可变测试运行记录]
    P --> V[recover 派生证据适用性]
    V --> G[当前 Git HEAD / refs / diff]
    V --> H[可选实时 GitHub PR 查询]
    P --> C[项目规则与测试输入声明]
    M -.按项目配置可选.-> X[SQLite Task Engine]
    X --> DB[(本机 state.sqlite3)]
    DB --> EV[task / lease / event / outbox 事务]
    G --> I[集成事实]
    H --> I
    I -.不自动改变.-> A[项目正式验收权威]
    C -.不能代替.-> A
```

图表达来源边界，不表示所有项目都必须启用 PR 查询或 SQLite Task Engine。项目业务需求和正式验收属于消费项目；GitHub PR/CI 与 Git 是代码集成证据；MAEF recover 只读计算并报告差异。

### 7.1 读取、写入与恢复

1. `progress init` 为新项目创建 schema v3（或显式选择 v2）；不会自动迁移已有账本。
2. 记录操作先读取 manifest 和实体当前 revision，校验引用/ID、证据路径及变更，再以 expected revision 写入。
3. 测试运行按独立 ID 追加，不覆写原始 result、commit 或 artifact 引用；后续适用性由快照和 Git 变化计算。
4. `progress check` 验证结构和引用；`progress recover` 再读当前 Git 工作区/提交、可用的远程事实及项目交接，生成状态诊断。Recover 为只读，不修改项目状态或 Git 引用。
5. 远端访问不可用或关联不足时标 UNKNOWN；缓存远程跟踪分支不是实时 GitHub 状态。

## 8. 崩溃恢复与迁移兼容

### 8.1 崩溃恢复模型

隔离故障探针在临时模型的 JSON 临时文件写入后/原子 replace 后、SQLite commit 前/后中断子进程，核对重开后的状态。测试边界应为旧完整值或新完整值，不应出现半个 JSON；SQLite commit 前回滚、commit 后保留新值。

```mermaid
flowchart TD
    S[读取并校验当前状态] --> W[写临时文件或准备事务]
    W --> F{故障发生位置}
    F -->|JSON replace 前| O[恢复旧的完整记录]
    F -->|JSON replace 后| N[读取新的完整记录]
    F -->|SQLite commit 前| R[事务回滚至旧状态]
    F -->|SQLite commit 后| C[读取已提交的新状态]
    O --> Q[重新运行 check / recover]
    N --> Q
    R --> Q
    C --> Q
    Q --> U{证据或引用无法确认?}
    U -->|是| UNKNOWN[保留 UNKNOWN / 阻止继续写入]
    U -->|否| RESUME[由项目授权决定是否继续]
```

这些是本机进程中断模型，不是突然断电、磁盘缓存、Windows、网络文件系统或硬件故障的证明。审计明确记录 progress 写入当前没有显式 fsync 父目录的限制。

### 8.2 v1/v2/v3 兼容与显式迁移

- v1 历史账本和 v2 单快照继续支持读取；v3 为新建项目默认格式，显式 `--schema-version 2` 可创建 v2。
- 已有 v1/v2 项目不因安装/初始化/检查/恢复而自动迁移。
- 迁移需项目维护者显式执行并提供期望 revision；先保留源字节备份、生成每任务/测试对象与摘要，完成等价核验后最后写迁移 manifest 切换权威。
- 回退在确认当前数据未被后续修改时才允许；已有写入或摘要不一致时 fail closed，不能用旧备份覆盖新事实。
- 迁移不改变原始测试 PASS/FAIL，不把旧记录缺少的快照补造为 CURRENT；需要复核的证据保持 UNKNOWN_NEEDS_REVIEW。

```mermaid
flowchart LR
    A[现有 v1/v2] --> P[维护者明确授权 + expected revision]
    P --> B[保存原始字节备份]
    B --> G[生成 v3 任务/测试文件]
    G --> V[校验对象、摘要与引用]
    V --> M[最后写 manifest 切换权威]
    V -->|校验失败| KEEP[保留原权威，报告失败]
    M --> C[继续 v3 写入]
    C --> RB[受保护回退，仅在未发生后续改变时]
```

## 9. ADR、批准记录与授权边界

| 决策 | 历史候选/初始状态 | 最终状态和证据 | 不包括 |
|---|---|---|---|
| 状态语义分离；原始测试结果不可改写 | PR #76 的 ADR 草案 | Issue #73 最终用户决定批准；PR #77/#80 实施 | 不能自动验收或认证测试操作者 |
| v3 按任务 JSON/revision；新项目默认 v3 | 审计提出的任务文件候选 | 用户评论 7451420533 明确批准；PR #78–#80 实施 | 不自动迁移现有项目 |
| v1/v2 兼容与显式、可回退迁移 | 审计/计划中的兼容候选 | ADR-STATE-003 APPROVED；PR #78–#80 测试实施 | 不授权任何消费项目真实迁移 |
| 保留 SQLite Task Engine 为可选，避免第二权威 | 实验比较 SQLite 优点与路径隔离限制 | ADR-STATE-003 决策 | 不建立第二 SQLite 权威或双写同步 |
| Git Worktree 间交付，revision 冲突需审查 | 审计发现不同任务文件可减少冲突 | ADR 明确同一任务跨 Worktree/设备无严格互斥 | 不提供分布式锁/共享 lease |
| 远端 CAS | 本地 bare remote 实验中的候选 | 不在批准范围；专项实施延后 | 不可称为已实现或已验证 |
| 发布/消费项目接入 | 后续可能需要 | 每项仍需自身批准；Issue #73 明确未授权 Release/tag 及 IMU 迁移 | 本 ADR 不构成发布或项目权限 |

现行正式决策文件是 [ADR-STATE-003](../decisions/ADR-STATE-003-v0.3.0-任务级状态权威与恢复.md)。本文没有修改它的状态或范围。Issue #73 另有后续 S0/S1/S2 归档评论；它们用于记录完成情况，不能扩大最终批准边界。

## 10. 历史实施计划与实际结果

| 阶段 | 原计划 | 实际结果/证据 | 状态 |
|---|---|---|---|
| V3-D0 | 按明确授权精简并批准 ADR | ADR-STATE-003 APPROVED；以 PR #80 交付 | IMPLEMENTED |
| V3-P0 / S0 | 解耦 `allowed_paths` 与证据适用性；测试事实和任务/验收状态分离 | PR #77（Merge Commit `c10bdfbcad528c29e8ac869a1afb340ed6652531`） | IMPLEMENTED |
| V3-P1 / S1 | 任务文件和局部恢复；迁移/回退明确；旧 v1/v2 保持兼容 | PR #78（Merge Commit `0ff7d32db5df30b4cd7bdcf7f8a604d56140df23`） | IMPLEMENTED |
| 验收修复 | 新 Worktree 首次记录 v3 测试的最小缺陷修复，隔离迁移/回退核验 | PR #79（Merge Commit `0e9ebfd671b4dad0e2c8b73f1646040b73f16e33`） | IMPLEMENTED |
| v0.3.0 最终集成 | 更新批准后的 ADR、默认格式、契约/Skill/版本并通过 CI | PR #80（Merge Commit `8d3d1b4b4c671004c9bc34764cc290c68589db5e`），当时运行时版本 `0.3.0` | IMPLEMENTED |
| V3-P2 | 同 Worktree 并发/租约边界；远端 CAS 单独提案或 PoC | 本机 Task Engine 有 lease/fencing；远端 CAS和跨设备严格互斥未实施 | 部分现有能力；远程保证 UNKNOWN/未批准 |
| V3-P3 | 在有消费项目授权时隔离验证迁移 | IMU revision 60 只在临时副本重放；正式 IMU 账本未迁移 | 隔离验证完成；正式项目迁移未做 |
| V3-P4 | 按实际规模及获准消费项目验证 | 合成压力、历史 revision60 隔离重放已归档；真实硬件/跨设备未测 | 有限实验完成；生产与硬件 UNKNOWN |

计划/验收细节见 [`V0.3.0-状态管理实施与验收计划.md`](../roadmap/V0.3.0-状态管理实施与验收计划.md)、[验证记录](../../quality/reports/v0.3.0-state-audit/validation.md)、[Issue #73](https://github.com/zwdjoin/maef/issues/73) 及各 PR。Issue #73 与 ADR 已完成其框架批准范围；Issue #75 的新会话盲测仍需单独执行。

## 11. 测试和验收标准

### 11.1 原始设计验收

历史验收至少覆盖：

1. `progress check` 结构有效与 `progress recover` 证据仍适用分别判断。
2. PASS/FAIL/NOT_RUN、测试 commit、artifact 引用不可被迁移/恢复重写。
3. 写入授权范围不替代验证输入声明；未知输入或不可读取 Git 差异时 UNKNOWN。
4. 同任务 revision/token 冲突拒写；竞争只允许一个有效接管者；不同任务独立写入不产生无关任务全局冲突。
5. JSON/SQLite 在建模故障边界中只能恢复旧完整值或新完整值；陈旧 fencing token 被拒绝。
6. v1/v2 原格式读取、v3 新建、显式迁移备份、manifest 最后切换、受保护回退；失败不得覆盖原权威。
7. PR、CI、任务 DONE 和正式验收各自保持独立；远端无法访问或 Git 关系不足时 UNKNOWN。
8. 源码外 wheel、CLI、Skill 清单/摘要和版本规则一致。

### 11.2 实际执行证据（历史）

- PR #76 审计：定向 `test_progress.py` / `test_maef.py` 87 passed、10 subtests；实验脚本覆盖 72 组配置和 15 项故障/fencing 探针；当时 PR 必需 CI 与独立复核通过。
- PR #77：S0 状态语义修复与回归测试，Issue #73 评论记录必需 CI 和合并后 CI 成功。
- PR #78：S1 任务级 JSON/局部恢复及兼容迁移，评论记录完整回归与 CI。
- PR #79：first-v3-test worktree 缺陷修复，记录定向/full tests、源外 wheel 与最终隔离验证。
- PR #80：ADR、默认 v3、版本 0.3.0、CLI/Schema/兼容测试及必需 CI通过；Issue #73 最终交付评论记录全量测试 281 passed、41 subtests，wheel/CLI/Skill 验证。

上述是历史归档证据，不是本轮重新运行的测试，也不代表真实 IMU 硬件或双设备试验通过。原始测试数据与限制见验证记录和 `quality/reports/v0.3.0-state-audit/`。

## 12. 与 MAEF 0.3.20 实际实现的关系

基线在本轮开始时以 GitHub 实时 `origin/main` SHA `774ec5aa159e67860b48537a32b1be681b158814` 核对，`pyproject.toml` 和 `src/maef/__init__.py` 均为 `0.3.20`。以下只对仓库源码/契约/测试作静态对照；本轮没有运行功能测试。

| 设计能力 | 当前实现证据 | 现状判断 | 差异/限制 |
|---|---|---|---|
| v3 project manifest、task/test 文件和局部 revision | `src/maef/progress.py`：`_v3_snapshot`、`_v3_records`、`task_record`、`test_record`、`project_record`；`docs/contracts/PROJECT_PROGRESS.md` 的 schema v3 部分 | IMPLEMENTED | 当前读写格式/字段以契约为准，本文不重复当作完整 API 文档 |
| v1/v2 兼容与显式 v3 迁移/回退 | `progress.py` 的 `initialize`、`migrate`、`rollback`；`tests/test_progress.py` | IMPLEMENTED | 不自动迁移任何现有项目；消费项目迁移另授权 |
| 写权限与验证影响分离 | `progress.py` 的 `allowed_paths` 和 `verification_inputs` 校验及恢复适用性；PR #77 相关测试 | IMPLEMENTED | `verification_inputs` 不是完整代码依赖图；没有声明/证据不足仍需 UNKNOWN |
| Test Record 原始事实不变、适用性派生 | `progress.py` test/evidence snapshot 与 recover；`PROJECT_PROGRESS.md` 的 evidence snapshot/适用性契约 | IMPLEMENTED | 记录自身不是测试签名或可信执行证明 |
| 可选 SQLite Task Engine | `src/maef/tasks.py`、`src/maef/storage.py`、`tests/test_maef.py` | IMPLEMENTED（可选独立机制） | 每 Worktree 本地数据库；不与 progress v3 自动同步，不是跨设备权威 |
| lease、过期恢复、fencing token | `tasks.py:57-126`；`tests/test_maef.py` fencing/过期/并发恢复测试 | IMPLEMENTED（单 SQLite 库范围） | 不能保护任意外部副作用；不形成分布式锁 |
| 本机原子写和 revision 检查 | `progress.py` 的 `_lock`、`_atomic_write` 和 expected revision | IMPLEMENTED（契约边界内） | 无跨设备严格互斥；目录 fsync/Windows/网络文件系统承诺不在契约中 |
| GitHub PR 实时对账 | `progress.recover` 的可选 remote 查询和 PR reconciliation；`PROJECT_PROGRESS.md` | IMPLEMENTED（按需/权限） | 网络、权限或引用不足保持 UNKNOWN；不是验收判断 |
| 远端 CAS / 跨设备任务排他 | 审计提出 PoC 候选；ADR 明确排除 | 未实现 / 未批准 | 不能描述为支持 |
| 需求、产品验收与授权权威 | 项目自身文件/授权主体 | 不由 MAEF 代管 | MAEF recovery 输出不批准、不迁移、不验收 |

当前源文件路径可定位到上述模块；测试证据需按当前 main 实际命令和 CI 记录核对。这里的“IMPLEMENTED”不代表所有操作系统、存储介质、并发模型或消费项目均验证通过。

## 13. 风险、未决事项与当前限制

1. **原始聊天缺失：** 没有找到原始讨论逐字稿/附件；对其内容无法复原的部分明确 UNKNOWN。Issue #73、PR #76、ADR、验证记录是当前可审计的主要来源。
2. **跨设备互斥：** 多 Worktree 同一任务严格排他、远端 CAS 和 exactly-once 执行没有实现/验证，仍需独立批准和试验。
3. **运行身份与可信证据：** 文件记录/摘要不认证 Agent 或测试者身份；审批身份认证、测试签名不是本 ADR 的交付。
4. **故障范围：** 历史模型探针为本机进程异常，不覆盖突然断电、磁盘缓存、网络文件系统、Windows、时钟偏差或真实设备故障。
5. **实验外推：** 合成更新基准不能预测具体项目完整 CLI 的延迟或节省，也不是 Token 统计；SQLite 写入量未测。
6. **真实项目边界：** IMU revision 60 仅在临时副本重放，未改正式账本、未连真实硬件；UIM 等其他项目不因框架 ADR 被自动迁移。
7. **单一权威选择：** 项目同时启用 progress 记录和 SQLite Task Engine 时必须按其自身规则明确谁是正式任务权威，不能假设存在双向同步。

## 14. 来源追溯矩阵

| 设计内容 | 主要来源 | 本文位置 | 证据/决策状态 |
|---|---|---|---|
| 原有状态问题及 IMU r60 例子 | [`V0.3.0-状态管理架构审计.md`](../research/V0.3.0-状态管理架构审计.md)、验证报告 | 第 2 节 | VERIFIED；为特定账本的隔离重放 |
| 需求/任务/测试/PR/验收解耦 | Issue #73 授权评论、ADR-STATE-003、PR #77/#80 | 第 3、9、10、12 节 | APPROVED + IMPLEMENTED（批准的精简范围） |
| JSON/SQLite 比较 | [`V0.3.0-状态存储与并发实验.md`](../research/V0.3.0-状态存储与并发实验.md)、`bench-results.json` | 第 5 节 | VERIFIED（简化模型）；完整生产选型不由数据推出 |
| 多 Agent 并发与 Worktree 冲突 | `git-boundary-results.json`、审计报告、ADR | 第 6 节 | 本机临时仓库实验 VERIFIED；跨设备能力 UNKNOWN |
| Task Engine 状态机、lease 和 fencing | `src/maef/tasks.py`、`src/maef/storage.py`、`tests/test_maef.py` | 第 4、6、12 节 | 当前源码 IMPLEMENTED；限同一数据库边界 |
| 崩溃一致性 | `crash-results.json`、`crashcheck.py`、实验报告 | 第 8 节 | 进程中断模型 VERIFIED；断电/介质崩坏 UNKNOWN |
| 任务级 JSON、revision 与局部恢复 | Issue #73 评论、ADR、PR #78/#79、当前 progress 契约 | 第 5、7、8、10、12 节 | APPROVED + IMPLEMENTED |
| 迁移与兼容/回退 | ADR、路线图、PR #78/#79、`tests/test_progress.py` | 第 8、10、12 节 | APPROVED + IMPLEMENTED；真实消费项目迁移不在批准范围 |
| 远端 CAS、跨设备严格互斥 | 实验报告、ADR 未纳入范围、Issue #73 最终授权评论 | 第 6、9、13 节 | CANDIDATE / NOT APPROVED / UNKNOWN；未实现 |
| 分批实施及验收标准 | [`V0.3.0-状态管理实施与验收计划.md`](../roadmap/V0.3.0-状态管理实施与验收计划.md)、PR #77–#80 | 第 10、11 节 | 计划条目逐项标明 IMPLEMENTED 或未完成 |
| 历史原始聊天具体措辞 | 未发现仓库或 Issue/PR 可访问原文 | 第 1、13 节 | UNKNOWN；不得从记忆补写 |

### 14.1 主要来源索引

- [Issue #73：v0.3.0 状态管理审计与技术选型](https://github.com/zwdjoin/maef/issues/73)，尤其用户授权/最终决策评论 `7451420533` 和 S0/S1/S2 交付评论。
- [PR #76：源码审计、实验、候选 ADR 与计划](https://github.com/zwdjoin/maef/pull/76)。
- [PR #77：状态语义解耦](https://github.com/zwdjoin/maef/pull/77)。
- [PR #78：任务级状态文件与局部恢复](https://github.com/zwdjoin/maef/pull/78)。
- [PR #79：v3 Worktree 首条测试记录与最终验收修复](https://github.com/zwdjoin/maef/pull/79)。
- [PR #80：v0.3.0 最终集成](https://github.com/zwdjoin/maef/pull/80)。
- [Issue #75：设计知识持久化与跨会话交接](https://github.com/zwdjoin/maef/issues/75)。

## 附录 A：来源历史和实验复现入口

可复用的仓库路径：

- `docs/research/V0.3.0-状态管理架构审计.md`
- `docs/research/V0.3.0-状态存储与并发实验.md`
- `docs/decisions/ADR-STATE-003-v0.3.0-任务级状态权威与恢复.md`
- `docs/roadmap/V0.3.0-状态管理实施与验收计划.md`
- `quality/reports/v0.3.0-state-audit/validation.md`
- `quality/reports/v0.3.0-state-audit/bench-results.json`
- `quality/reports/v0.3.0-state-audit/crash-results.json`
- `quality/reports/v0.3.0-state-audit/git-boundary-results.json`
- `src/maef/progress.py`、`src/maef/tasks.py`、`src/maef/storage.py`
- `tests/test_progress.py`、`tests/test_maef.py`

实验脚本在原报告中有复跑命令；完整环境、原始统计口径和实验夹具修正也留在报告中。实验仅用于重现当时结论，不应在生产数据目录执行。
