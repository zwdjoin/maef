# MAEF 当前交接检查点

## 2026-12-04 当前：通用需求状态管理

- 工作分支 `codex/requirements-management`，独立副本 `/private/tmp/maef-req-management`；用户工作区和既有改动未动。
- PR #32 仍开放且未合入；PR #33 以 PR #32 提交 fb15621 为直接父提交并延续同一 REQ-001 条目，确认保留完整目标/范围/验收和来源，未建立第二需求权威。REQ-001整体PROPOSED；本次只授权通用需求状态管理及MAEF自身需求状态维护。
- 新增只读 `maef requirement check --registry FILE`；progress check 明示记录有效、任务完成和产品验收为不同结果。规则/Skill复用项目文件，不放MAEF产品数据到模板。
- MAEF自身需求对账见`docs/requirements/README.md`。历史CHG有既有授权记录，但其正式需求编号映射及需求级验收未知；未以旧任务DONE标记VERIFIED。
- 测试：定向需求和状态用例通过；MAEF/进度相关套件64 passed、10 subtests，排除宿主敏感worktree回归一项。全量测试228 passed、38 subtests、1 failed；同一Worktree测试在干净基线及当前分支均失败，证据见`quality/reports/requirement-management-20261204/`，因此不是本轮回归。历史完整性PASS，Skill同步PASS，源码外wheel核对8项Skill资源及同步清单通过，安装后CLI和需求检查正常。
- 未验证：其他平台Worktree探测表现、ChatGPT独立新会话恢复、消费项目自有需求表端到端试用。独立评审意见见`docs/requirements/REVIEW.md`。
- 本次最终核验时 PR #33 head 为 `0b62531e7a6acc469cb1ce599286ac27ee506f06`；该 head 的 document-contract、base 3.11/3.12/3.13、contracts 3.11/3.12/3.13 检查均为 SUCCESS。GitHub branch protection 的 required approving review count 为 0，conversation resolution 开启且无未解决线程；GitHub Review 记录数为 0。Codex 独立只读评审未发现本批新增阻断，但不能替代非作者 GitHub Review。PR #33 保持 OPEN，未合并；PR #32 草稿仍 OPEN，因为其有效内容尚未进入 main。每次新提交后应重新核对PR实时head与CI。集成还需满足用户授权边界。
- 实现与独立PR交付已完成；主线集成待评审/用户批准；ChatGPT新会话恢复和消费项目实际应用验收未完成。下一阶段是PR集成后开展真实项目应用验证，不新增需求管理功能。

## 2026-12-02 当前：项目自主协作与恢复改进

- 当前任务：按用户授权改进MAEF Skill的项目识别/能力选择、授权任务连续推进、轻量状态更新与跨会话恢复；不建设新调度器、数据库或面板。
- 授权来源：用户附件《MAEF 第一阶段改进：项目自主研发、进度跟踪与跨项目复用》及后续明确“重新执行之前的任务”。允许修改MAEF Skill、通用启动/交接规则和现有部署模板；消费项目只读兼容验证，不修改消费项目仓库。
- 开发状态：工作分支 `feature/maef-autonomous-project-workflow`，worktree `/workspace/maef-autonomous-project-workflow`，基于 `main` / `origin/main` `3e404f7613907db9b980e35a84310825c25609f6`。另一个MAEF worktree `/workspace/maef` 在本批开始前已有暂存变更，本轮保持原样且未纳入。
- 进度记录：MAEF `.maef/progress.json` revision 11；规则改进任务及消费项目只读兼容核对均关联到准确提交和证据并记录完成，原有历史不变。
- 验证：实现/状态基线提交 `865e79a51522a69b976938bd199e9157a1c3b56b` 上 progress/task/deployment/Skill 回归为 102 passed、18 subtests passed；Skill 同步、diff检查通过。中间一次消费者中立性回归失败已保留原输出，修复后通过。只读兼容核对结果、边界及证据见 `quality/reports/MAEF-PHASE1/`。
- 进度工具：`progress check` 为 VALID（revision 11）；只读 `recover` 返回 NEEDS_REVALIDATION，原因是旧 `TASK-PROGRESS-001`、`TASK-REFERENCE-001` 及更早提交上的测试证据仍陈旧/保留。当前本批两个任务和最新验证没有被标为陈旧。正式验收仍由项目规则决定。
- 兼容结论：Skill可识别项目任务、授权、依赖和正式验收边界；MAEF通用进度/任务原语不等于消费项目要求的完整调度与验收链。被核对项目有阻塞时保持阻塞，不复制任务或更改其状态。
- 主线/远程/正式验收：实现已在本地分支，尚未合入或推送；MAEF正式发布/验收状态未改变。PR/CI尚待提交并推送后核实。
- 当前下一步：提交最终账本/证据元数据；按现行 Git 分支策略推送，基于最新提交检查 PR、CI 和必要评审，再按已授权范围集成。

MAEF此前的项目解耦PR #19、恢复PR #18和分支/恢复规则PR #17已合入当前main；不要沿用下方旧的“PR待合并”描述作为当前状态。

## 本轮：框架与消费项目解耦

- 工作分支：`feature/generic-framework-boundary`。
- 工作目录：`/workspace/maef`。
- 目标：清除活跃核心代码和默认入口中的项目专属假设；隔离已有案例资料；保留旧 sidecar 部署锁兼容；验证多个任意名称项目可独立使用同一 MAEF 版本。
- 授权来源：用户本轮“MAEF 通用框架与具体项目解耦”请求。仅修改 MAEF 仓库，不修改消费项目仓库。
- 当前状态：核心集成提案按通用项目名生成；新集成记录与部署锁分开；新 sidecar 不要求项目工程目录，旧引用清单仍可读取。消费项目的历史工作流、模板、路线图和任务记录保留在 `examples/consumers/`。旧版集成锁占用部署锁路径时会保全并说明需显式迁移。
- 验证结果：完整 pytest 为 205 passed、38 subtests passed；集成/部署针对性用例 59 passed。临时任意命名项目已通过初始化、集成、sidecar 部署和审计，状态 CLEAN；独立 wheel 安装后 CLI、恢复入口和部署也通过。环境冒烟、历史资产边界、Skill 同步、wheel 内容校验和 diff 检查通过。独立代码审查发现的旧锁兼容提示已修复并通过回归测试。PR #19 最新 head 的 CI 状态须恢复时从 GitHub 核实。
- Git：功能实现与兼容性修复均已提交并推送到 `feature/generic-framework-boundary`；PR [#19](https://github.com/zwdjoin/maef/pull/19) 指向 `main`。最新提交、CI、PR 评论及合并状态恢复时均需查询 GitHub 当前值。
- 正式验收：尚未完成；MAEF 本地验证不代表消费项目兼容性或产品验收。

## 恢复方式

先检查当前分支、工作区及 Worktree，再阅读本交接和 `PROJECT_STATUS.md`。运行针对性测试及完整现有测试；确认默认入口与活跃核心代码没有具体消费项目假设。先核对分支、工作区和 PR 当前 head；查询最新 CI、未解决评审问题及合并状态。若所有质量门禁通过，按现有授权完成合并；结束前确认是否有未推送的重要成果。
