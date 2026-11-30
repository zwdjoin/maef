# MAEF 项目上下文

## 2026-12-01 当前有效：实际项目应用优先

用户已明确调整策略：停止非必要历史恢复、全量能力审计、新架构和通用治理扩展；保留现有成果与候选状态。未完成PR只修实际使用阻断，不扩范围。以原生多Agent Skill、任务分工、worktree、自动测试、工作日志和进度恢复支撑UIM；87项全能力、生产治理和完整自主闭环不是MVP前置。

固定试用运行版本：maef-core 0.1.0，Git db21bb9dba19f602908c9c6dd04ec6fe302a1a99（PR13合并，Python/Docs CI成功）。包版本号不足以辨别版本，必须同时记录SHA。最小使用与限制见docs/workflows/UIM_MVP_USAGE.md。当前文档变更不要求消费项目升级或改规则；旧候选计划不自动排入执行队列。

后续仅由UIM真实阻断驱动框架修改。低风险改动只读本节、当前任务及直接契约，保留一份准确SHA/命令/退出码/短交接；按风险使用专项测试与适量独评，不重复全量审计/多份报告。安全、公共接口、审批和阶段放行继续遵守有效规则。已有“开发前全量历史核对”要求收敛为首次或出现来源/复用疑问时定向核对，不反复加载历史全量上下文。

下一步：在UIM有效授权内选一项产品任务/证据核对任务，按本使用说明开始；若被项目规则阻断，只列具体决策并继续独立获准工作。框架不再主动新增研发批次。本轮未修改UIM；UIM PR6/PR1仍OPEN，MAEF当前无未完成实现PR（查询时点）。


## 2026-11-30 当前：全量能力审计与候选路线

审计基线main17ac006953327d2eb90c870450f97f9a276b8d05，独立分支audit/full-capability-20261130。本轮只审计/证据/文档/候选规划，不批准ADR、不改功能代码、不迁历史、不升级UIM、不合并或发布。主Agent组织源码/历史/架构依赖/测试及独立一致性核查。

统一矩阵复用docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml的full_audit_20261130增量，87项覆盖A–F及新增维护工具；原30类/旧M1快照保留，不把旧待合并状态当当前事实。总入口docs/research/FULL-AUDIT-20261130.md；详细源码/历史/架构/证据报告同前缀；原始输出quality/reports/full-audit-20261130/。

main本轮维护176项及38subtests通过，history/Skill同步通过；这不是任务执行链/业务/生产验收。P1/P2独立发行及真实旧库UNKNOWN；历史Coordinator/Gate/Bridge及指标算法未全部接入。任务token转换、过期VERIFYING、知识一致性、旧DEP-FIX仍须按具体证据处理。UIM #2/#3查询仍OPEN，#3基于#2分支；本轮不延续旧合并工作或变更UIM。

候选路线更新原RELEASE_PLAN.md，首批任务更新原DEVLOOP-001实施与验收计划，全部PROPOSED。建议下一项FA-T01（DEP-FIX首次journal与未知目录对账），需单项实施授权。接手先检查Git及总报告/矩阵/REVIEW.md，不把已有progress账本旧任务DONE或旧下一步作为本审计的新批准；本轮交接只以此文档及准确Git为准。

## 2026-11-29 当前：项目引用显式复核

用户授权本次通用实现和隔离试用。新增project reference-review默认只读计划、显式apply、reference-review-recover。实现b95ce19，仅更新已登记owner=project外部引用，计划绑定真实HEAD/锁/精确路径前后摘要/证据。证据不认证审批；首次部署无锁仍重新deploy plan。契约PROJECT_REFERENCE_REVIEW.md补齐旧PROJECT_REFERENCE_REVIEW_GAP.md中的接口缺口，原缺口文档保留历史，不代表新信任根已获批准。

旧DEP-FIX的无journal目录清理和handover双写仍开放；未知操作先对账阻断。引用事务已日志化、按旧/新/外部状态恢复；不自动清理未知结果。UIM专属材料留UIM，旧聊天中的已部署说法不能作本轮事实。UIM实测由独立试用分支记录，MAEF不放行其M0/M1或业务验收。

专项29项已通过，90d566b维护回归173项及38subtests通过；最终准确提交独立复审和wheel检查见quality/reports/reference-review-001/。来源增量M1-source-map.json，能力增量REFERENCE_REVIEW_CAPABILITIES.yaml，任务REFERENCE-REVIEW-001.md。本分支仅评审交付，不合并、发布或迁库。恢复先读Git及报告，再运行progress recover；不要将旧任务DONE继承为本任务完成。

## 2026-11-29 当前：原生协作进度关联

本轮按用户请求实现需求变更→任务→测试→实现SHA→证据→下一步的项目自有账本，新增maef progress init/record/check/recover；主Agent在分工、测试、提交、阻塞与交接时单点更新。契约docs/contracts/PROJECT_PROGRESS.md；Skill及原TASK/STATUS/WORKLOG/HANDOVER模板同步，不改变原Task/SQLite权威、不新增scheduler。

准确实现6cb4144dbec6d1731aa9ae7c920e53c8cf7c4e41，完整147项与38 subtests、专项19项通过；原生独立评审稳定SHA无阻断。实际需求及测试链保存在.maef/progress.json，证据quality/reports/PROGRESS-001/。失败测试保留，复跑新ID，恢复发现代码/证据变化需复核；账本不认证授权或验收。

当前独立分支feature/progress-traceability-20261129；真实wheel源码外旧能力及新progress检查通过；PR #9（https://github.com/zwdjoin/maef/pull/9）已创建，5727b66的push/PR CI全部通过；账本revision3记录实现DONE，下一步用户评审，不自动合并。新会话先检查Git，再运行maef progress recover --project ROOT并读取revision/阻塞/下一步。原Skill PR #8已合入main a01ee5b；下方待合并措辞为历史记录。未改UIM、数据库、保护规则、全局Skill或发布。

## 2026-11-29 Skill主线整合与同步维护

用户已授权Skill能力合main、以后MAEF更新同步Skill、保持原有能力。本分支从main 57f7e6e整合技能分支78f23fd，新增同步实现457e579：canonical Skill随wheel交付到安装前缀share/maef/skills，默认只读CI检查代码/契约/版本/Skill漂移与wheel完整性，显式复核后才refresh清单。AGENTS和docs/contracts/SKILL_SYNC.md记录后续维护约定；外部已复制的用户Skill须显式更新，不自动覆盖或冒充宿主加载。

本机128项及28 subtests通过；真实wheel源码外烟测保留22Schema、7部署资源及原CLI/部署恢复交接能力，6份安装Skill文件逐字相同。src/maef和历史原件相对main未改，未削弱原测试。证据quality/reports/SKILL-MAIN-SYNC-001/。独立评审已通过，待最新PR CI后按用户授权合main，不发布或迁库，不改UIM。

## 2026-11-29 当前定位：原生多Agent与经验Skill优先

用户明确重申MAEF面向大型系统开发，尽量利用Codex原生多Agent自动协作，主要沉淀实际问题的可复用解决方案，并在开发前通过Skill建立项目规则。方向记录docs/decisions/NATIVE-FIRST-001.md；维护技能草案skills/maef-native-development/SKILL.md。复用历史Native资料，不新增调度/模型循环或数据库。

此前MVP样例仅证明文件协作，不构成原生多Agent大型开发验收。DL-01及DEVLOOP五项ADR仍候选，不作为所有MVP验证的统一前置。下一批优先真实获批小系统的原生分工/测试/评审/集成及经验反馈。当前技能仅仓库内可审查产物，未全局安装或配置宿主，加载NOT_VERIFIED；消费项目规则和审批状态不变。

愿景：通过可持久、可追溯的工程知识和受控执行状态，支持人类、ChatGPT 与 Codex 跨会话持续开发软件，并可复用于多个项目。

- 工程：`/Users/zwd/work/project/maef`；远程：`git@github.com:zwdjoin/maef.git`；主分支 main。
- 原始交付 Core v0.1.0：基础可运行原型，非生产批准；原始提交 `09c9c8f0e6d973214b873b6fb6feea8b519e6bad` 与附注标签 v0.1.0 不移动。
- UIM 为首个验证项目，使用独立仓库；业务规范、代码、数据库及验收状态不迁入 MAEF。本次仅只读核对历史报告和适配资产，未改动 UIM。
- ChatGPT 负责需求、架构、技术决策和评审；Codex 负责开发、测试、问题分析与工程交付。批准须有真实来源，不因提交或接管而授予生产基线批准。
- 讨论先归档为候选，需求/架构变更经评审批准；禁止依赖聊天记忆恢复正式状态。
- 历史 P2.5 和原生 Skill 已找到，但尚未迁入当前仓库；先复用评估，再决定迁移方案。版本号不代表已证明的演进关系。

权威入口：README.md、AGENTS.md、PROJECT_STATUS.md、HANDOVER.md、docs/architecture/ARCHITECTURE.md、docs/contracts/CONTRACTS.md、management/README.md。

当前恢复阶段已进入第一批集成PR：历史原件在historical/独立保存，当前src/maef仍0.1.0。第一批只恢复和隔离验证，后续按docs/restoration/batch1-capabilities.yaml小范围实际接入，不将归档视作架构/生产批准。

2026-11-29 M1最新实施状态：已在`feature/m1-deployment-handover`按限定授权完成项目部署/升级/恢复及文件交接实现；独立PR #4已创建（https://github.com/zwdjoin/maef/pull/4），最新head及CI需从PR查询。所有目标写入均在临时项目。恢复行为、边界、验证与未验证项见`docs/contracts/PROJECT_DEPLOYMENT.md`及`quality/reports/m1-deployment/verification.json`。Codex角色配置为CONFIGURED_NOT_HOST_VERIFIED，D1-D3和生产/UIM/DB批准不变。

2026-11-29 最新：第一批 PR #1 已合并到 main a2a28264b411df91730658dfc13cca222a476b0a；第二批仅受维护只读 scope-audit，详见 docs/restoration/BATCH2.md。归档原件没有激活为运行包；显式适配能力只涉及 H2-C16，不改变正式批准、数据库及 UIM 边界。

2026-11-29最新有效：PR #2按获批c9cfa9d已合并，合并点1e173872ccd4bc71027a477dcca2e33d8dd03ea7；main CI成功。下一建议为H2-C01只读领域契约校验，仍为候选，见docs/restoration/NEXT_CAPABILITY_RECOMMENDATION.md；原有阶段交接保留作历史，不能将候选视作实施批准。

2026-11-29 H2-C01最新：只读参考校验CV-01～CV-04获限定实施授权，独立分支完成适配/本地81项与原26项验证、22资源wheel验收，独立PR待审；详见docs/contracts/CONTRACT_VALIDATION.md。其他ADR、Schema语义、数据库、生产和UIM批准不变。

H2-C01正式评审入口：https://github.com/zwdjoin/maef/pull/3 ，OPEN不自动合并；修正测试后的fa4fed0全部14项CI成功，完整证据在quality/reports/contract-validation/，最新head以PR为准。

2026-11-29当前有效：PR #3按精确获批ef36836合并于c11b7acc1f279449a9834063404bd0ef9b73424c，主线7项检查成功。C01/C16仅限定子能力接入；最新台账CAPABILITY_STATUS_AFTER_PR3.yaml和后续计划POST_PR3_CAPABILITY_PLAN.md在docs/restoration/。推荐M1受控部署升级+Native协作/文件交接，仍是计划，不批准新能力实施、ADR、数据库、保护规则或UIM变更。

最终b95ce195d727c62048911727793842c11ea127fd维护回归176项、38 subtests通过，专项29通过；准确SHA独立复审无阻断，真实wheel源码外验证通过。账本新增本轮ID，保留旧任务历史，revision4。
