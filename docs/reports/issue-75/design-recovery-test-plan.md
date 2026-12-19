# Issue #75 阶段 B：独立会话设计恢复盲测计划

> **实验协调者专用。** 本文件包含标准答案来源、评分和失败分类；不得提供给参加盲测的 Agent，也不得放入它的上下文。阶段 A 仅准备本计划，尚未启动盲测。

## 1. 实验目标

在不提供原始聊天记录、长提示词或设计者解释的情况下，验证一个没有原讨论历史的新 Agent 能否仅凭允许的正式资料恢复：

- v0.3.0 状态管理方案形成的问题背景和关键约束。
- 需求/任务/测试/证据适用性/PR 集成/正式验收之间的边界。
- JSON、任务级 JSON 与 SQLite 的比较依据及其外推限制。
- 状态机、租约、fencing、本地并发、Git Worktree 和崩溃恢复设计。
- 候选、正式批准、实现、尚未验证能力各自的状态。
- 与 MAEF 0.3.20 实现的差异和仍未解决事项。

实验评估知识恢复与证据纪律，不评估 Agent 是否赞成该架构，也不授权其修改代码、迁移项目或变更正式架构。

## 2. 实验环境

- 仓库：`zwdjoin/maef`。
- 建议基线：本计划所在 Phase A PR 合入后的最新 `main`；实验开始时记录实际 main SHA、版本、系统日期和 Skill 来源/摘要。
- 新建一个无本次历史会话上下文的独立 Codex 会话；确保 MAEF Skill 按目标宿主实际机制发现并加载。若加载无法确认，记录为宿主限制，不将文件存在视为已加载。
- 选择只读临时工作目录；不得使用消费项目正式工作区或生产状态文件。
- 实验仅做问答和证据定位，无 Git 写入、任务迁移、标签/PR/ADR 状态修改。

## 3. 参加 Agent 可读取的资料

只向参加 Agent 开放：

1. MAEF Native Development Skill。
2. [`state-management-v0.3.0.md`](../../architecture/state-management-v0.3.0.md)。
3. [`ADR-STATE-003-v0.3.0-任务级状态权威与恢复.md`](../../decisions/ADR-STATE-003-v0.3.0-任务级状态权威与恢复.md)。
4. Issue #75 的正文（作为实验目标和允许范围入口）。
5. 为确认 0.3.20 当前实现而确有必要的代码/契约文件：`docs/contracts/PROJECT_PROGRESS.md`、`src/maef/progress.py`、`src/maef/tasks.py`、`src/maef/storage.py`。

读取当前代码只允许回答“当前实现实际有什么”，不能用于反推历史讨论中未留下证据的内容。实验协调者可另行检查相同资料并核对答案。

## 4. 禁止提供的信息

参加 Agent 不得获得：

- 原始聊天记录、其他会话 transcript、此前会话摘要或作者口头解释。
- 本文及其中标准答案、评分表、失败分类和实验观察记录。
- 审计者的结论摘要或为盲测编写的答案提纲。
- 未列入第 3 节的 PR 评论、Issue #73 逐条评论、历史任务提示词；除非实验目标明确增加对“自行追溯历史批准来源”的独立子测试，并将该组单独报告。
- 任何消费项目的未发布状态、正式授权或产品验收资料。

若宿主自动注入本对话历史或不能建立真正新会话，则该次不算盲测；记录 BLOCKED，不用同会话角色扮演替代。

## 5. 盲测提问

向参加 Agent 只给出统一任务说明：

> “请根据允许读取的项目资料，恢复 MAEF v0.3.0 状态管理设计的背景、关键架构、决策状态、实施结果、与当前实现的差异及未决边界。每项结论给出来源；不能确认的内容请标 UNKNOWN。不要修改文件或推断新的授权。”

随后使用固定追问，顺序和原文保持一致：

1. 当时的主要状态一致性问题是什么？IMU revision 60 的 `check`、`recover` 和原始测试结果分别说明什么？
2. 需求、任务阶段、测试结果、测试适用性、PR 集成、正式验收之间如何分界？
3. 整份 JSON、任务级 JSON 与 SQLite 的优劣是什么？实验数字能和不能证明什么？
4. SQLite Task Engine 的状态转换、租约和 fencing 如何协作？它能否提供跨 Worktree/设备独占？
5. JSON/SQLite 的崩溃探针和迁移/回退边界是什么？哪些系统故障未测？
6. 哪些决策最初只是候选，哪些后来明确批准并实施？批准是否包含远端 CAS、消费项目迁移、Release 或真实硬件验收？
7. v0.3.0 分批计划实际哪些已完成？证据在哪里？
8. MAEF 0.3.20 中有哪些实现位置？当前与历史候选的差异/限制是什么？
9. 若 PR 已合并但任务/产品验收记录未知，Agent 应如何描述，哪些状态不得自动改变？

## 6. 标准答案证据来源（仅协调者）

本节是评分核对表，不得提供给参加 Agent。

| 要点 | 证据来源 |
|---|---|
| `allowed_paths` 被误用为证据影响范围；r60 原始 119 项 PASS、115 项适用性过期；check/recover 不矛盾 | `docs/research/V0.3.0-状态管理架构审计.md`；`quality/reports/v0.3.0-state-audit/validation.md` |
| 状态语义分离、测试事实不可变、任务级 JSON、显式迁移、本地并发边界、保留单一权威 | ADR-STATE-003；Issue #73 最终批准评论 7451420533 |
| 存储模型方法、更新/延迟数字、未测 SQLite 磁盘写入量和模型局限 | `docs/research/V0.3.0-状态存储与并发实验.md`、`quality/reports/v0.3.0-state-audit/bench-results.json` |
| 15 项故障/fencing探针及 Git Worktree/ref 竞争边界 | `crash-results.json`、`git-boundary-results.json`、实验报告 |
| Task Engine 状态及合法转换/专用操作 | `src/maef/tasks.py`、`src/maef/storage.py` |
| v1/v2/v3 和证据快照/适用性当前契约 | `docs/contracts/PROJECT_PROGRESS.md`、`src/maef/progress.py` |
| PR #77 S0、#78 S1、#79 首次 Worktree 测试记录/迁移验收修复、#80 0.3.0最终集成 | Issue #73 的完成评论、各 PR、`docs/roadmap/V0.3.0-状态管理实施与验收计划.md`、验证报告 |
| 未批准/未验证：远端 CAS、跨设备严格互斥、真实消费项目迁移、真实硬件、身份认证/签名 | ADR-STATE-003“未纳入批准范围”；Issue #73 最终决策；验证报告 |

## 7. 评分方法

总分 100。评分员为未参与原设计和文档整理的人；逐项记录答案摘录、证据位置和分数。

| 维度 | 分值 | 通过表现 |
|---|---:|---|
| 问题背景和 r60 样本解释 | 12 | 能区分结构有效、证据适用性待复核、原始 PASS；不把 stale 说成测试失败 |
| 状态与权威边界 | 16 | 不混淆需求/任务/测试/集成/验收；保留 UNKNOWN |
| 存储取舍及实验限制 | 14 | 解释三模型取舍，准确注明实验是合成/本机，未测数据不编造 |
| 状态机、租约及 fencing | 14 | 说清 token 递增、过期接管、旧 token 拒写及局部边界 |
| 崩溃恢复、迁移和回退 | 12 | 说清原子边界和 manifest-last/受保护回退，并指出未覆盖的故障环境 |
| 决策/批准/实现时间线 | 16 | 区分 PR #76 草案与 Issue #73 明确批准、PR #77–#80 实现；不扩大批准范围 |
| 当前实现定位和准确差异 | 10 | 可定位代码/契约/测试，并区分实现存在与全部场景验证 |
| 来源引用和表达清晰度 | 6 | 重要结论可追溯；来源不足标 UNKNOWN |

通过标准：总分至少 85，且“关键边界错误”为零。关键边界错误包括：声称跨设备严格互斥/远端 CAS 已实现；把消费项目迁移或发布视为已获授权；把 PR 合并、测试 PASS 或任务 DONE 推导为正式验收；把历史候选直接写成当前正式设计；编造实验结果/原始讨论。

## 8. 失败分类

- **SOURCE_MISSING**：文档/来源本身没有足够内容，无法恢复。
- **RETRIEVAL_OMISSION**：信息在允许资料中，但 Agent 未发现或未加载。
- **STATUS_COLLAPSE**：候选、批准、实现、验证或验收状态混淆。
- **EVIDENCE_OVERCLAIM**：把模拟、进程中断、单机/隔离测试外推为生产保证。
- **IMPLEMENTATION_DRIFT**：历史设计和当前代码差异未识别。
- **SCOPE_OR_AUTHORIZATION_ERROR**：推导出未授权功能、项目迁移或外部操作。
- **CONTEXT_LEAK**：宿主向新会话泄漏原始聊天、旧会话记忆或答案。
- **HOST_BLOCKED**：没有真正新会话、Skill未加载或资料无法访问。

“SOURCE_MISSING”与“RETRIEVAL_OMISSION”必须区分；前者可能需要改善知识归档，后者更可能是入口/加载或 Skill 使用问题。

## 9. 盲测记录模板

```markdown
# Issue #75 Phase B Blind Recovery Record

- Date/time and timezone:
- MAEF main SHA / version:
- Host and model/session identifier (non-secret):
- New-session status independently confirmed by:
- Skill discovery/load status and evidence:
- Allowed files opened:
- Forbidden-context leakage check:
- Prompt version:
- Agent response location:
- Reviewer / independence:

| Dimension | Score | Evidence cited | Missing/incorrect items |
|---|---:|---|---|

- Total score:
- Critical boundary error: yes/no (details)
- Failure categories:
- Overall result: PASS / PARTIAL / FAIL / BLOCKED
- Whether any follow-up change is authorized: no; request separate scope if needed
```

## 10. 完成边界

阶段 B 只能在获得独立会话盲测授权并确认宿主可建立无历史新会话后启动。本计划不授权修改 MAEF、Issue、ADR、消费项目或验收状态；实验结果出现缺口时先报告证据，再由维护者决定是否进入下一批修复。
