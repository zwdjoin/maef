# MAEF Framework Closure：只读工程审计报告

审计日期：2026-12-07（Asia/Shanghai）  
仓库：[zwdjoin/maef](https://github.com/zwdjoin/maef)  
基线：`main` / `cbf6c44ab5a37a6d3ec14c8d7a771deec78b7dba` / `0.3.4`  
范围：代码、测试、Skill、契约、工程文档、GitHub Issues/PR/CI。**只读**：未修改仓库、消费项目或 GitHub；未部署、迁移、清理、发布或集成。

状态定义：PASS=实际执行成功；FAIL=实际执行失败；NOT_RUN=未执行；UNKNOWN=证据或权限不足。能力分类采用 IMPLEMENTED、IMPLEMENTED_NEEDS_HARDENING、VERIFYING、PARTIALLY_IMPLEMENTED、NOT_IMPLEMENTED、DEFERRED、OBSOLETE。

## 1. 总体结论

MAEF 0.3.4 已具备通用研发协作 Skill 和一组确定性本地工具：任务状态、项目进度、验证证据快照、项目知识、范围审计、部署计划/恢复、Skill 分发均有实现及自动化测试。本次全量测试 **298 passed、40 个子测试 passed**；同步、环境、历史资产边界、文档契约和插件打包检查均 PASS。

这不是完整自主研发平台：原生 Agent 调度由宿主提供；Simple/Standard/Strict 目前只保存为项目元数据，不能切换工具或质量门禁；events/outbox 没有发送端；任务状态和 Progress 是不同用途的状态记录，不具备跨库事务一致性；本地证据哈希不是身份认证或正式验收。消费项目真实闭环、宿主发现/加载以及独立新会话恢复仍须按场景核验。

本次确认 **两个 P1 已有功能缺陷**：

1. `projects.initialize` 在写入初始化记录后才创建目录。若目录创建失败会留下半初始化状态；同名重试返回“已初始化”，但不会补齐缺失目录。
2. `knowledge.capture/publish` 的文件写入和 SQLite 事务不是原子操作。故障后 reconcile 无法发现所有遗留文件或恢复发布状态，重试可能因独占写入冲突失败。

未确认 P0 缺陷。Issue #58、#59、#71 仍需其要求的真实项目/新会话验证；#70 明确暂缓；#74 已有修复和隔离场景证据，可建议维护者确认后关闭；#75 仍是未获实施授权的提案。

## 2. 审计基线与 GitHub 状态

| 项目 | 实际结果及证据 |
|---|---|
| main / 版本 | `cbf6c44ab5a37a6d3ec14c8d7a771deec78b7dba`、MAEF `0.3.4`；GitHub main ref、`pyproject.toml`、`src/maef/__init__.py`、Skill sync 一致 |
| 工作区 | `/workspace/maef` 属于另一分支且已有 staged 用户修改；没有用作审计基线或写入。P0 worktree 亦保留原状 |
| PR #85 | 已以 Merge Commit 合入 `cbf6c44`；PR head `d542dc171b317dcaf219b545979ae4cac2d80ae1` |
| 开放 PR | GitHub open PR 列表为空 |
| main 保护 | 分支 API 显示 `protected=true`，可见 7 项 required checks。Protection 详情 API 返回 403，因此正式审批数量、管理员绕过等细项 UNKNOWN |
| main CI | Python CI run `47678852873`、Docs run `47678852904` 成功；PR #85 head 的 7 项检查均 success |
| 必需检查 | `base (3.11)`、`base (3.12)`、`base (3.13)`、`contracts (3.11)`、`contracts (3.12)`、`contracts (3.13)`、`document-contract` |
| #85 独立评审证据 | PR 描述自述最终 head 评审通过，但 GitHub review、issue comments、review threads 查询均为空；不能据此断言评审未发生，评审身份/最终 SHA 记录为 UNKNOWN |

`quality/reports/verification-evidence-snapshots/validation.md` 仍保留“最终文档修改待最终复评”的旧文字，而 PR 描述称最终 SHA 已评审。应由维护者依真实原始记录统一；不得补造证据。

## 3. 本次验证

在 `/tmp` 临时克隆精确 main SHA 执行，避免在 MAEF 工作区生成缓存或产物。

| 检查 | 结果 |
|---|---|
| 全量测试 | PASS：`pytest -q -p no:cacheprovider tests`，298 passed、40 subtests passed，30.32 秒 |
| Skill 同步 | PASS：`python scripts/verify_skill_sync.py`，版本 0.3.4 |
| 环境检查 | PASS：`scripts/verify_environment.py`；不代表消费项目/真实 Runner 已验收；该环境无可选 JSON Schema validator |
| 历史资产边界 | PASS（有限）：`tools/history/verify.py`，原始成员 389、物理文件 248、别名 141；不证明历史运行时被启用 |
| 文档 CI | PASS：`doc-check.yml` 的 9 个必需文件均存在且非空 |
| `git diff --check` | PASS |
| Skill/Plugin ZIP | PASS：`package_skill_plugin.py --commit cbf6c44...` 成功，provenance 绑定版本、提交和 sync SHA；分发诊断 BUILT/SOURCE_COMMIT_VERIFIED |
| ZIP SHA-256 | Plugin `96a78d4f89c5bbeb6df393bdf237355943d0afd7c826ebb1687fd2961e12c9e9`；Skill `0f548468f69473989173b0e6b85f4a7ad63f6fda597a72855e7b4009de79278e` |
| 宿主安装/发现/实际加载 | UNKNOWN：打包不等于宿主安装或加载 |
| 消费项目新会话恢复 | NOT_RUN：不以同会话回读代替真实新会话 |

首次环境尝试有一次因临时 venv 依赖版本/缺失导致失败；改用精确 main 源码和隔离环境后通过。该情况记录为环境问题，不隐去也不归为产品失败。

## 4. 九大领域审计

### A. 多 Agent 协作 Skill — IMPLEMENTED；宿主加载 VERIFYING

权威规则在 `skills/maef-native-development/SKILL.md` 与 `references/{agent-contract,task-routing,git-and-quality,startup,progress,maintenance}.md`；角色配置在 `.agents/roles/`。`tests/test_skill_sync.py` 和全量测试通过。规则覆盖任务分解、输入输出、风险评审、小批次、Bug 修复及恢复；未发现需新增 Agent 角色或工作流。宿主执行能力不由 MAEF 强制，文件存在不等于实际加载。

### B. 项目知识与上下文 — IMPLEMENTED_NEEDS_HARDENING

代码：`src/maef/knowledge.py::{capture,propose,approve,publish,reconcile}`、`context.py::build`、`feedback.py`；测试 `tests/test_maef.py`。知识审批 actor/evidence 不具身份认证，文档已说明。

**P1 复现**：capture 先写源文件后入 SQLite；事务失败留下未登记文件，reconcile 遍历数据库记录，不能发现该孤儿文件。publish 先写目标文件后提交 DB；DB 失败回滚为 APPROVED，但目标已存在；reconcile 对 APPROVED 只检查 source，不检查目标；重试因独占写入失败。通过隔离临时试验注入 `Store.event` 故障复现，未改仓库。

### C. 任务与状态机 — IMPLEMENTED；outbox sender DEFERRED

代码：`tasks.py`、`storage.py`；revision、TTL lease/fencing、events/outbox 同 SQLite 事务。测试 `tests/test_maef.py` 覆盖过期任务、fencing、恢复、并发单胜者。lease 不认证身份、不代表正式执行凭据；finish 只要求证据路径，不做产品验收。outbox 没有发送端，契约明确它不是现有功能。Task 是本地执行协调，Progress 是项目进度/验证账本，应避免项目侧重复维护同一状态。

### D. Progress 和恢复 — IMPLEMENTED；真实消费项目闭环 VERIFYING

代码：`src/maef/progress.py`，测试 `tests/test_progress.py`。实现 v1/v2/v3、迁移/回滚、expected revision、Git/PR/CI 恢复、verification_inputs、快照及依赖传播。P85 检查确认：未声明输入与显式空输入区分；MAEF 写入入口生成测试快照；任务 revision/依赖变化使证据失效；旧 PASS 原文保留但旧证据适用性 UNKNOWN；Git 对象缺失/远端不可用保守处理；check/recover 共用账本校验。测试覆盖旧 PASS 不复活、远端不可用、squash PR、传递依赖、快照校验及恢复摘要。哈希不是防篡改签名；输入声明完整性仍由项目负责。真实新会话/消费项目恢复未在本次执行。

### E. 需求管理与追溯 — PARTIALLY_IMPLEMENTED

`requirements.py` 和 `tests/test_traceability.py` 检查结构、字段和引用；不提供审批引擎或实施授权，不会自动完成正式产品验收。提出、批准、授权、实现、测试、合并、产品验收必须分别记录。#58/#59 实际验收仍未闭环。

### F. 契约、范围与证据 — IMPLEMENTED_NEEDS_HARDENING（身份认证不属于现能力）

`contract_validation.py`、`scope_audit.py`、`candidate_evidence.py`、`reference_review.py`；对应 `tests/test_{contract_validation,scope_audit,candidate_evidence,reference_review}.py`。路径解析拒绝越界，Git 只读检查限制 hook/config 注入；candidate evidence 只表示可送独立评审，scope audit 检查提交路径不认证批准者，也不覆盖所有未提交状态。缺可选 validator 时能力受限，不能将 schema 合法推导为业务验收。

### G. 项目部署与集成 — IMPLEMENTED_NEEDS_HARDENING

`projects.py::{audit,initialize,integrate,scaffold}`；`deployment.py::{apply,audit,recover,clean}`；测试 `tests/test_deployment.py`、`tests/test_maef.py`；契约 `docs/contracts/PROJECT_DEPLOYMENT.md`。冲突保护、计划摘要、journal、恢复和清理均有实现。多文件部署不是文件系统原子事务，锁只约束合作进程；本次没有实际部署/清理。

**P1 复现**：`projects.initialize` 先写 `.maef/project.json` 再建所需目录。模拟 `knowledge/inbox` 被普通文件占用后，初始化失败但配置残留；移除阻碍后同名重试返回 already initialized，目录仍缺失。具体代码 `src/maef/projects.py::initialize`。

### H. Skill 打包与版本分发 — IMPLEMENTED；宿主加载 VERIFYING

`pyproject.toml`、Skill `sync.json`、`scripts/verify_skill_sync.py`、`scripts/package_skill_plugin.py` 有版本与 SHA 核验。本次源码同步、包构建、provenance 均通过。源码正确、ZIP 正确、安装、宿主发现、实际加载是五个不同状态；后三者本次未做账号/宿主操作。

### I. CI、评审与持续交付 — IMPLEMENTED_NEEDS_HARDENING

`.github/workflows/ci.yml`、`doc-check.yml` 配置 Python 3.11–3.13 矩阵及文档、同步等检查；main 7 项 required checks 有效，PR #85 head 和 main runs 均成功。没有证据支持降低门禁。#71 的交付成本优化目前只有一个 MAEF 样本，缺复杂度匹配的真实项目样本。#85 评审证据存在前述不一致。

## 5. 功能清单

| 能力 | 分类 | 证据 | 未闭环点 |
|---|---|---|---|
| 原生协作 Skill、规则按需加载 | IMPLEMENTED | Skill references；`tests/test_skill_sync.py` | 宿主发现/加载 VERIFYING |
| 原生 Agent 分工 | VERIFYING | `.agents/roles/`、agent-contract/task-routing | 宿主行为非 MAEF 强制 |
| 项目审计/初始化/集成提案 | IMPLEMENTED_NEEDS_HARDENING | `projects.py`、`tests/test_maef.py` | 初始化半完成缺陷 |
| 知识捕获/提案/批准/发布/对账 | IMPLEMENTED_NEEDS_HARDENING | `knowledge.py`、`tests/test_maef.py` | 跨资源失败恢复缺陷 |
| 上下文构建、会话/反馈记录 | PARTIALLY_IMPLEMENTED | `context.py`、`feedback.py`、CLI | 不是跨设备同步或权威业务状态 |
| task revision/lease/fencing/恢复 | IMPLEMENTED | `tasks.py`、`storage.py`、`test_maef.py` | 身份认证/正式验收不在能力内 |
| SQLite events/outbox | PARTIALLY_IMPLEMENTED | `storage.py`、CONTRACTS | 无 sender，DEFERRED |
| Progress v1/v2/v3、恢复与证据快照 | IMPLEMENTED | `progress.py`、`test_progress.py` | 真实消费项目完整验收有限 |
| 需求追溯检查 | PARTIALLY_IMPLEMENTED | `requirements.py`、`test_traceability.py` | 无自动授权/正式验收 |
| JSON Schema/契约 | IMPLEMENTED | `contract_validation.py`、contract tests | 不检查业务语义/审批身份 |
| Git 范围审计 | IMPLEMENTED | `scope_audit.py`、tests | 只审提交路径，不认证授权主体 |
| 候选证据/引用评审保护 | IMPLEMENTED | `candidate_evidence.py`、`reference_review.py` | 本地证据不认证 Reviewer 身份 |
| Sidecar 部署/审计/恢复/清理 | IMPLEMENTED | `deployment.py`、`test_deployment.py` | 非多文件原子事务；现场部署未测 |
| Skill sync/版本/安装副本诊断 | IMPLEMENTED | `verify_skill_sync.py`、tests | 受提供路径/宿主可观测范围限制 |
| Plugin/Skill ZIP 和 provenance | IMPLEMENTED | `package_skill_plugin.py`、package tests | 宿主安装/加载未知 |
| Simple/Standard/Strict 差异化自动门禁 | NOT_IMPLEMENTED | 初始化只记录模式；README 明确说明 | 不是当前能力，不应误宣称；不建议为闭环新增 |
| 云端 scheduler、outbox sender、Token 自动统计 | DEFERRED | 架构/Issue #70 边界 | 用户已暂缓或不属于当前职责 |
| 历史冻结资产运行时 | OBSOLETE/DEFERRED | `tools/history/verify.py` | 保留追溯，不进入当前运行路径 |

## 6. 跨模块一致性

| 关系 | 结论 |
|---|---|
| Skill ↔ 代码/契约 | 总体一致；Skill 是指导规则而非宿主权限强制 |
| Task ↔ Progress | 责任可区分，但不是跨库原子一致；项目须避免重复权威 |
| Progress ↔ Git/PR/CI | 基本一致；缺远端信息保持 UNKNOWN，不伪造恢复 |
| Requirement ↔ Task/Test | 仅结构/引用追溯；不自动晋级授权或验收状态 |
| Knowledge ↔ Git/SQLite | 权威用途有区分，但异常时文件与数据库可能失配（P1） |
| Deployment ↔ Project | 有冲突保护/journal；多文件操作靠恢复而非原子提交 |
| Version ↔ Skill | 0.3.4、manifest、打包来源 SHA 一致 |
| CI ↔ handover/review | CI 通过；个别报告仍有旧评审描述，需对账 |

## 7. GitHub Issue 对账

| Issue | 目标/已实现 | 剩余条件与建议 |
|---|---|---|
| [#58](https://github.com/zwdjoin/maef/issues/58) | 阶段授权继承与研发进度；#62 已合并规则，当前 `status:verifying` | 缺撤销/过期/冲突负向测试和独立新会话恢复；保持 OPEN/VERIFYING |
| [#59](https://github.com/zwdjoin/maef/issues/59) | 需求与功能 PR 同批追溯；消费项目 PR 已有证据，但状态曾延后到 #35 | 缺新会话恢复及后续真实批次同批对账；保持 OPEN/VERIFYING |
| [#70](https://github.com/zwdjoin/maef/issues/70) | Token/研发成本自动统计，OPEN 无标签 | 明确暂缓；Token 数不可获取，不估算，保持 DEFERRED |
| [#71](https://github.com/zwdjoin/maef/issues/71) | 减少状态补记造成重复 CI/评审，`status:verifying` | #72 有一个优化样本，IMU 批次不可作严格同类对照；保留验证，必要质量门禁不降 |
| [#74](https://github.com/zwdjoin/maef/issues/74) | allowed paths 与证据失效逻辑分离，OPEN 无标签 | #83 报告记录 7 个隔离场景通过并建议关闭；维护者确认是否要求真实项目证据后再更新 |
| [#75](https://github.com/zwdjoin/maef/issues/75) | 设计知识持久化及 ChatGPT–Codex 交接，`status:proposed` | 提案、未实施授权；保持 proposed/deferred，不视作缺陷 |

不能仅凭标签判断完成。提出、批准、实施授权、实现、测试、PR 合并、产品验收是不同事实。

## 8. PR/CI 对账

- #85 合入 `cbf6c44`，Merge Commit，7 个 required checks 成功。
- #84 Skill 路由与 Bug 修复短路径；#83 backlog 验证；#82 Skill 分发诊断；#80–#76 进度/状态能力；#72/#69/#68 效率与恢复记录均已合并。
- 当前无开放 PR。
- #85 GitHub review API 无可见评审记录，P85 验证报告仍写待复评，PR 描述却称最终 SHA 已评审。结论 UNKNOWN，维护者应查原始记录；不补造。

## 9. 整改建议（不含新功能）

### P1-A：修复初始化失败后的幂等恢复

- **现象/根因**：`projects.initialize` 先保存配置再建目录；失败残留使重试短路。
- **影响**：新项目进入“记录已存在、目录未建齐”的不一致状态。
- **最小方案**：先预检所有目标路径再写记录，或同名/模式幂等重试时只补建缺失空目录；绝不覆盖已有文件。
- **测试/验收**：用普通文件阻挡必需目录，首轮失败；解除后重试成功；已有配置和用户文件不变；不同名称/模式不能被静默复用。
- **兼容性/决策**：低；属已有功能 bug。实施仍需按现行授权。

### P1-B：修复知识文件和 SQLite 的崩溃恢复

- **现象/根因**：文件先写、DB 后提交，reconcile 不能发现所有孤儿文件及 publish 遗留目标，重试会冲突。
- **影响**：失败操作留有未解释文件，用户重试被阻塞，知识状态与实际文件不同。
- **最小方案**：复用现有记录增加最小可恢复阶段，或扩展 reconcile 安全识别孤儿/目标/DB 状态；冲突时停止，不覆盖。无需新数据库或调度系统。
- **测试/验收**：capture/publish 在写文件后注入异常；重启后区分可续作、冲突、需人工处理；重试幂等；未批准知识绝不被发布。
- **兼容性/决策**：可能涉及记录契约；若需公共格式变化，先提交最小方案供维护者决策。

### P2-A：核实 P85 最终评审记录

查找真实独立评审原始证据，统一现有报告中的 SHA/结论；若证据不存在则保持 UNKNOWN。验收是文档与实际评审 SHA 一致，技术评审与正式账户审批分列。

### P2-B：按真实项目收敛 #58/#59/#71

分别验证授权过期/撤销、新会话恢复、需求同批追溯、可比效率样本。不得把一个综合报告当所有 Issue 的验收；不得降 CI 或编造 Token。#74 由维护者确认后关闭；#70/#75 保持暂缓/提案。

### P3：维护性整理

少量重复定义/导入和历史文档索引可在碰到时顺手处理；不构成闭环阻塞，不建议启动大重构或清理历史资产。

## 10. 建议顺序和闭环验收标准

1. 修复 P1-A，并增加初始化失败/重试测试。
2. 修复 P1-B，先确定现有知识文件/SQLite 契约和故障注入验收。
3. 核实 P85 评审原始记录；没有证据就保留 UNKNOWN。
4. 根据真实项目逐项完成 #58/#59/#71 验收；维护者决定 #74 是否关闭；#70/#75 不扩大实施。
5. 保持所有 required checks；每次修复通过针对性和完整回归，合并后复核 main/CI。

**框架闭环标准**：两个确认 P1 有最小修复和异常恢复测试；全量测试、同步、包和必需 CI 通过；评审证据绑定实际 SHA 或明确 UNKNOWN；每个开放 Issue 的代码、测试、授权、验收、剩余条件可区分；必要的消费项目/新会话验证来自真实执行。无需实现 deferred scheduler、outbox sender、Token 统计或模式引擎。

## 11. 用户/维护者决策

本轮审计无需新增决策且没有改动。后续实施前需要按 MAEF 现有授权确认 P1-A/P1-B 是否纳入修复批次；若知识公共契约要变化，再审议兼容方案；维护者查核 #85 的原始独立评审证据；维护者决定 #74 关闭所需证据。审计不更改任何 Issue 状态。

**最终状态**：只读审计完成，未整改。MAEF 适合进入“停止扩张、修复既有缺陷、完成真实验收”阶段；在 P1 和关键真实验证闭环前，不应宣称框架全部完成。

## 12. 证据索引

- 核心代码：`src/maef/{projects,knowledge,context,tasks,storage,progress,requirements,contract_validation,scope_audit,candidate_evidence,reference_review,deployment}.py`
- Skill：`skills/maef-native-development/SKILL.md` 和 `references/`
- 测试：`tests/test_progress.py`、`test_deployment.py`、`test_maef.py`、`test_traceability.py`、`test_contract_validation.py`、`test_scope_audit.py`、`test_candidate_evidence.py`、`test_reference_review.py`、`test_skill_sync.py`
- 分发：`scripts/verify_skill_sync.py`、`scripts/package_skill_plugin.py`、`skills/maef-native-development/sync.json`
- CI：`.github/workflows/ci.yml`、`doc-check.yml`
- P85 报告：`quality/reports/verification-evidence-snapshots/validation.md`
- Issue 汇总：`docs/reports/MAEF_BACKLOG_VALIDATION_2026-12.md`
