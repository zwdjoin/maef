# MAEF 跨会话交接

## 2026-12-01 用户沟通规则已更新

已将中文自然语言、产品成果优先、简短固定汇报顺序、用户/开发者/执行信息分层及决策说明要求写入维护Skill、根协作规则和新项目模板。技术记录继续保留，用户汇报不默认展开；不新增报告引擎或重复报告。现有项目的旧Skill/AGENTS副本须显式同步，不自动覆盖。下一步继续实际项目支撑，本次仅规则文字及同步记录；验证见本次提交与Skill同步命令结果，未运行产品测试。

## 2026-12-01 当前有效：实际项目应用优先

用户已明确调整策略：停止非必要历史恢复、全量能力审计、新架构和通用治理扩展；保留现有成果与候选状态。未完成PR只修实际使用阻断，不扩范围。以原生多Agent Skill、任务分工、worktree、自动测试、工作日志和进度恢复支撑UIM；87项全能力、生产治理和完整自主闭环不是MVP前置。

固定试用运行版本：maef-core 0.1.0，Git db21bb9dba19f602908c9c6dd04ec6fe302a1a99（PR13合并，Python/Docs CI成功）。包版本号不足以辨别版本，必须同时记录SHA。最小使用与限制见docs/workflows/UIM_MVP_USAGE.md。当前文档变更不要求消费项目升级或改规则；旧候选计划不自动排入执行队列。

后续仅由UIM真实阻断驱动框架修改。低风险改动只读本节、当前任务及直接契约，保留一份准确SHA/命令/退出码/短交接；按风险使用专项测试与适量独评，不重复全量审计/多份报告。安全、公共接口、审批和阶段放行继续遵守有效规则。已有“开发前全量历史核对”要求收敛为首次或出现来源/复用疑问时定向核对，不反复加载历史全量上下文。

下一步：在UIM有效授权内选一项产品任务/证据核对任务，按本使用说明开始；若被项目规则阻断，只列具体决策并继续独立获准工作。框架不再主动新增研发批次。本轮未修改UIM；UIM PR6/PR1仍OPEN，MAEF当前无未完成实现PR（查询时点）。


## 2026-11-30 收敛第二轮与分层门禁提案

已核实MAEF PR12进入main，UIM PR7进入仍开放的PR6分支（c1f65da）；本轮建立独立后续分支，不重做旧提取。通用接口补资源预算/根目录拒绝和只读重算测试，薄适配补缺能力BLOCKED与接口回归；批准、strict及正式任务状态不变。精确实现与实际测试见本仓库convergence-002报告；分层CR保持PROPOSED，用户批准前不生效。

## 2026-11-30 工程职责收敛

本轮只提取通用候选证据校验与项目薄适配；产品契约/门禁及批准权留UIM，未更改正式任务或M0/M1状态。MAEF入口docs/research/CONVERGENCE-001.md；UIM入口engineering/reports/convergence-001/README.md。三层开工/验收条件是待批提案，strict继续失败关闭。准确SHA、测试和独评以专属报告为准；不复用旧聊天部署/通过结论。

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

## 2026-11-29 最新补充：跨版本CI驱动修复

首轮CI仅Python3.13的循环链接错误分类失败，失败原件已保存。原作者按strict解析边界修复为6f6b339，测试/契约不放宽，原独立Reviewer再按准确SHA导出复审15项通过、无新增阻断。本机仅3.11；最新Linux/Python矩阵以PR当前head的CI为准。最终本机证据已更新final-verification.json，8eb58ac旧证据另存。Skill增加运行时版本异常语义回归经验。

## 2026-11-29 真实原生多Agent开发已验证

用户授权真实小系统验证及Skill改进，本轮在validation/native-inventory-20261129独立分支开发本地库存CLI/HTTP系统。三个原生子Agent分别持久层、传输层、独立测试；第四个独立Reviewer审查稳定SHA。契约先提交1207e2b，原实现81d406f，三项真实P2修复8eb58ac，经独立复审关闭；最终新系统15项通过，维护层120+20 subtests通过（维护源码未改），失败证据保留。

入口examples/native_inventory/README.md；证据quality/reports/NATIVE-INVENTORY-001/README.md及REVIEW.md。Skill已基于测试发现范围遗漏、运行时锁路径碰撞、错误协议边界和稳定SHA审查问题小范围改进；不是脚本模拟实现，也不声称原生实例=权限隔离。技能按路径实际读取，自动发现/全局安装仍未验证。

未改MAEF核心、UIM、数据库或保护规则，未自动合并/发布。下一步在其他获批任务验证这些经验的可迁移性和跨会话恢复；大型生产开发能力、Windows/网络文件系统等不在本轮结论内。

## 2026-11-29 当前定位：原生多Agent与经验Skill优先

用户明确重申MAEF面向大型系统开发，尽量利用Codex原生多Agent自动协作，主要沉淀实际问题的可复用解决方案，并在开发前通过Skill建立项目规则。方向记录docs/decisions/NATIVE-FIRST-001.md；维护技能草案skills/maef-native-development/SKILL.md。复用历史Native资料，不新增调度/模型循环或数据库。

此前MVP样例仅证明文件协作，不构成原生多Agent大型开发验收。DL-01及DEVLOOP五项ADR仍候选，不作为所有MVP验证的统一前置。下一批优先真实获批小系统的原生分工/测试/评审/集成及经验反馈。当前技能仅仓库内可审查产物，未全局安装或配置宿主，加载NOT_VERIFIED；消费项目规则和审批状态不变。

## 2026-11-29 文件协作MVP已开始实测

用户要求尽快开始MAEF MVP验证，本轮在validation/maef-mvp-20261129独立worktree执行，基线6fc5d18。真实CLI的临时合成项目验证通过：边车保护、测试失败及修复、范围PASS/越界BLOCK、跨进程交接恢复、缺失受管文件拒绝。入口scripts/validate_mvp.py，报告quality/reports/MVP-VALIDATION-001/README.md。维护层全量120 passed、20 subtests passed，历史完整性通过；首次依赖环境失败原始输出保留。

这是现有文件协作MVP的运行验证；样例修复为脚本夹具，不证明独立Reviewer或自主研发闭环。DL-01尚未实现，ADR保持PROPOSED。未启用模型/自动合并、未迁库或改UIM。下一步在已批准小任务试用原生Codex文件协作；若要自主闭环，限定实施DL-01并单独验收。已知引用更新与DEP-FIX缺口不关闭。

## 2026-11-29 当前有效：PR4/5合并及DEVLOOP-001设计

PR4已合并295197f4c4ba0bf67d43c47ca45aab8ac2524df5，PR5已合并f6e266b0b612ddc1b6b2a6c88840202cade17793；main两项CI成功。旧段落OPEN/堆叠状态仅作历史。本轮从最新main创建review/autonomous-development-loop；无运行核心改动。原始查询/源码摘要/完整性结果见quality/reports/DEVLOOP-001/audit.json。

已完成研发闭环代码审计、历史复用、官方能力调研、风险/证据/恢复设计及候选任务/验收计划。入口docs/research/DEVLOOP-001-研发闭环审计与设计.md、docs/decisions/ADR-DEVLOOP-001.md、management/tasks/DEVLOOP-001-实施与验收计划.md。全部PROPOSED，不启用自动合并/模型/数据库/保护规则，不改UIM。D1～D3/HIST-001批准状态不变。

下一步推荐限定授权DL-01离线门禁与事件模拟；DEP-FIX可独立安排：无journal操作目录清理和handover追加/锁摘要双写中断仍未修复。真实Reviewer隔离、额度API和生产合并闭环未验证；UIM M0/冻结/业务验收不放行。本轮仅文档检查和历史完整性，不将旧120/26测试计为本轮运行。


## 2026-11-29 接管：边车复核及引用更新缺口

PR #5仍堆叠于PR #4；已包含85d965a安全修复，并普通merge同步d582693的本轮复核记录。仅交接文件发生合并冲突，合并时保留两侧记录，无源码冲突。对准确b33dcae实施提交的部署/恢复专项39项重新通过；原件检查PASS_ORIGINALS_AND_BOUNDARIES。证据quality/reports/takeover-20261129/sidecar-verification.json。历史结果不计为本轮测试。

已明确正常项目自有文件更新缺少受控引用更新接口，详见docs/contracts/PROJECT_REFERENCE_REVIEW_GAP.md：audit报告变化，plan/apply/resume阻断；禁止手改锁或升级静默采纳。此处仅记录具体缺口和候选协议，不重复开发、不宣称已实现。模板写集不包含项目自有文件；现有测试已覆盖回滚不触碰外部文件。下一步评审该缺口的独立实现方案；PR保持开放，不自动合并或发布。scheduler/lease/runner/签名/数据库/Bridge及消费项目产品验收未因此接入或放行。

## 2026-11-29 正式接管复核

本机macOS ARM64，工作区接管时干净。PR #1～#3经GitHub接口核实已合并，PR #4保持OPEN。缺失受管文件保护已在85d965a5a516837d400508540a22ba1d4f04bd5f真实实现，本轮不重复开发。该准确实现提交的部署/恢复专项33项重新通过（exit 0），含缺失文件拒绝、锁及其他文件保持和未管理新资源首次创建；原始输出与命令在quality/reports/takeover-20261129/verification.json。历史测试数不作为本轮结果。

PR #5最新b33dcae已包含本修复，仍以PR #4功能分支为base；后续文档交付通过普通merge同步，不强推。A：部署/恢复专项验证通过；B：消费项目文件协作由其独立PR记录；C：scheduler/lease/fencing/runner/签名治理/DB/Bridge均未因此接入；D：消费项目M0与业务验收无放行。下一步评审PR，不自动合并或发布。

## 现有项目边车试用交接（2026-11-29，当前工作）

本轮具体入口：`docs/contracts/PROJECT_DEPLOYMENT.md` 的 project-sidecar、`docs/restoration/M1-source-map.json`、`docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml` 的 `m1_update.existing_project_sidecar`、`quality/reports/project-sidecar/verification.json`。MAEF 功能分支 `feature/existing-project-deployment-mode` 基于 M1 分支 head `6a1beb334634937b211e6b238e1f8162e662cffd`；实现提交 `0c6206859494bc5b40f8ff45bade01a3e518fcd5`，状态记录跟进提交 `971faf8c5f019de4d1f3d84b0e56d589b3314700`。PR #5（https://github.com/zwdjoin/maef/pull/5）base 为 `feature/m1-deployment-handover`；实现与状态记录提交的7类云端检查均通过，PR 保持 OPEN、不合并。PR #4 未获合并授权，仍保持原状态。实现只保留模板/锁为受管文件，外部项目入口和交接记录不进部署/升级/恢复写集；首次不创建活动记录，显式 handover create 才写项目自有记录。现有 Codex 配置/AGENTS 不动；host status 为 NOT_CONFIGURED。消费项目专属资料和试用证据仅保存在其独立 review 分支。

已实际通过本地专项37、全量118+20 subtests、基础15+25+6、环境探针和历史原件完整性检查。消费项目试用独立于MAEF仓库；项目专属适配报告、计划、原文件摘要和命令输出仅在消费项目自己的review分支。使用固定MAEF commit先plan-only，检查 `.maef` guard 和entries，无冲突后才apply；验证项目自有入口/配置和协作记录不变。只运行消费项目规则允许的只读工程检查，不伪造scheduler/lease/fencing，也不改任务、冻结或验收状态。执行显式handover create/recover，项目专属报告和证据由消费项目独立PR提交；不合并。

验收报告需分开：A MAEF M1部署/恢复；B 消费项目资料部署及文件交接；C scheduler/lease/runner 未实现或未验证；D 消费项目自身验收依据其真实gate输出，不因资料接入改变。两个仓库均不得发布或自动合并，仓库保护、数据库和项目既有规则均不变。消费项目专属结果不复制到MAEF管理文档。

## PR #4 受管文件删除保护修复交接（2026-11-29）

审查修复已在 `feature/m1-deployment-handover` 工作树实施：`src/maef/deployment.py` 的 plan 对锁内但磁盘缺失路径返回 `MISSING_MANAGED`；apply 在写入前拒绝，避免无声重建或锁摘要更新。旧资源路径被上游移除而本地也缺失时同样拒绝。锁外新资源仍可 `create`。测试新增删除已管理模板后的无写入保护和合法新增资源；既有恢复/回滚用例运行通过。详细证据见 `quality/reports/m1-deployment/review-fix.json` 与 `tests/test_deployment.py`。

PR #4 是主修复分支；PR #5 以 `feature/m1-deployment-handover` 为 base。修复提交推送后，将 PR #5 的功能分支通过普通 merge 同步主修复分支，禁止 force push。最终核对两个 PR 最新 head/CI；两者保持 OPEN，不合并。

## M1 部署/交接能力交付（2026-11-29，当前有效）

先读取 `docs/contracts/PROJECT_DEPLOYMENT.md`、`docs/restoration/M1-source-map.json`、`docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml` 的 `m1_update`、`quality/reports/m1-deployment/verification.json`。用户已授权仅实施计划中 M1 的DEP-01～04，D1～D3未批准。本分支从最新 origin/main `f9edf1b673cece8fa4597f6b183f992f669420ce` 建立。PR #4：https://github.com/zwdjoin/maef/pull/4；功能提交 `82f60645b85ce31486b76a285aff41908d8ccd70`，状态提交 `c522fd624820df0a2f4a49df4cb889132e126ae7`。PR head c522fd6 的Python 3.11/3.12/3.13基础与contracts矩阵以及文档检查均通过，详见验证JSON；后续提交须再次核验最新head检查。

交付含显式 `project deploy/upgrade --apply --plan-file`、deployment-audit、recover resume/rollback、deployment-clean、handover create/recover。计划stdout默认只读，hash绑定源资源及受影响路径前态；框架管理模板可升级，AGENTS/STATUS/WORKLOG/HANDOVER种入后归项目维护。写前持久化完整写集和操作日志，stage/backup/journal保留至显式清理。锁清单最后替换，不宣称多文件事务；发现外部修改即拒绝恢复覆盖。

本地全量维护测试112通过、20 subtests；新部署/恢复用例31通过；历史参考26通过；原件完整性、基础无extras CLI与源码外wheel全流程验证通过。首轮缺少extras和第一版journal恢复缺陷都有记录，已修复后重跑。PR CI以最新head为准。Codex profile只静态配置单个角色，`CONFIGURED_NOT_HOST_VERIFIED`，单Agent文字回退可用；无真实项目/UIM/DB/模型触碰。下一位复查源边界及PR云端检查，不合并。

## PR #3 合并与后续计划（2026-11-29，当前有效）

用户仅批准head ef368364fc19ef288697b1a705633cea1113ee24；核对目标main、最新14项检查全部成功、reviews/threads/行内评论无阻断。仓库仍未配置required checks。通过expected_head_sha限定的GitHub merge成功合并PR #3，合并点c11b7acc1f279449a9834063404bd0ef9b73424c，本地main已快进同步；功能分支/历史原件/来源/正式标签保留，不发布版本。

主线合并点7项检查成功：base/contracts各Python3.11/3.12/3.13+文档，包含原46、完整81、原参考26及源码外wheel验证；原始记录quality/reports/pr3-merge-2026-11-29/main-merge-ci.json。本轮本地只检查历史完整性、文档/台账/路径和Git范围，不把旧测试或静态检查算新运行。后续提交仅状态/计划/验证证据，不改变运行核心，最新main SHA按Git查询，避免自引用。

最新30类台账为docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml：2项限定子能力接入（C01/C16）、11项原型/手工部分支持、6项未接入、11项完整接入前置受阻。分类和每项未交付内容明确，不能当生产完成率；C01不含可信审批/域管理/运行loader，C16不证明基线信任或人审。

后续建议和具体决策见docs/restoration/POST_PR3_CAPABILITY_PLAN.md：推荐将C14受控部署升级+C18/C19原生协作资料+C12文件交接子集作为一个可运行批次（部署/检查/升级/恢复/交接），不再机械拆微小PR。三项真正架构决策D1定义权威及派生任务映射、D2外部审批信任根、D3运行库隔离/迁移边界均保持待评审，分别阻塞后续治理/执行/Bridge，不阻塞下一批模板部署设计及临时夹具。

本轮没有实施下一批、批准其他ADR、迁移数据库、修改仓库保护或升级UIM。以上取代历史段落中PR #3 OPEN/待合并等旧阶段状态；下一位先读此节、最新台账、计划及本批证据，再核对Git。下一行动是用户选择是否授权推荐M1范围，而非默认开始开发或部署真实项目。


## H2-C01 限定实施交接（2026-11-29，当前有效）

交付PR：https://github.com/zwdjoin/maef/pull/3 ，base main，保持OPEN不自动合并。功能提交a0cdfff3da8b18c7ff2ddc9d82ce12fbd680af99；测试注入修正提交fa4fed07dafe1a10b2b7298891cb59116eb12b89的14项云端检查全部成功（base/contracts各Python3.11/3.12/3.13+文档，push/PR各一组）。CI完成完整81项、原参考26项及源码目录外wheel验收。原始证据quality/reports/contract-validation/ci-validated-fa4fed0.json；后续仅记录交付，不改变实现，最终head按Git/PR查询。首轮失败及修复保留，不以旧head失败否认已验证新head，也不隐去失败。

用户已授权CV-01～CV-04，只限只读参考契约校验子能力；取代此前“下一建议尚未实施”状态，不批准其他ADR/Schema语义/数据库迁移/生产或UIM。功能分支feature/reference-contract-validation从最新origin/main 493d79b198a837c0d9ca03deae54437c8367d87b建立，独立PR待审，不自动合并。

显式命令maef contract validate --path PROJECT --schema-version 1.1。维护模块src/maef/contract_validation.py复用历史参考规则，22个Schema与原件逐字节一致；原件/manifest/provenance/任务状态模块不变。结构失败记录并跳过关联检查；拒绝重复键/合并键/别名、危险链接与越界读取、未知引用，设文件/总量/文档/扫描/深度/事件/诊断预算；仅离线registry。contracts可选依赖延迟加载，缺依赖JSON错误不自动安装；补足原date-time格式检查所需依赖，不改Schema。

实际本地验证：无extras原46项通过；完整81项（46旧+35新增）通过；历史原件临时副本26项通过；默认pytest只发现81；wheel离开源码目录的全新venv验证22资源及CLI通过。初次环境选错和epoch0比较差异原输出保留，不能把额外parity的25通过1失败写成维护层26通过；新维护层用合法但不匹配epoch2检查fencing，非法结构按授权跳过。CI分base/contracts明确运行，新增测试缺依赖直接失败，无skip伪装。

下一位先读docs/contracts/CONTRACT_VALIDATION.md、docs/restoration/H2-C01-source-map.json、H2-C01-capabilities.yaml和quality/reports/contract-validation/results.json/commands.json，再核对PR head与CI。仅H2-C01参考只读子能力有运行增量，其余29类状态不变；运行loader、审批及兼容协商仍未接入。最终SHA和PR链接在后续交付记录或Git查询；等待本PR评审后再决定合并，不发布版本。


## PR #2 合并与下一能力建议（2026-11-29，当前有效）

- 用户仅批准合并head c9cfa9d390d886db09b7c03af0204d62c12eb166；核对base main、8项成功检查、无评审/行内阻断；仓库未配置required checks。通过GitHub API指定expected_head_sha并使用仓库允许的merge方式，实际合并点为1e173872ccd4bc71027a477dcca2e33d8dd03ea7。本地main已快进同步，原功能分支/历史原件/来源/正式标签保留，未发布版本。
- 合并点main CI：Python3.11/3.12/3.13三项与文档检查全部成功；证据quality/reports/pr2-merge-2026-11-29/main-merge-ci.json。当前核心46项的合并后执行证据来自该CI，本轮未重复本地核心套件；本地历史完整性通过，历史参考contracts在临时副本26项重新通过。
- 以上事实取代旧段落中“PR #2 OPEN/待审/main仅第一批”等阶段状态；本轮后续仅文档与验证证据提交，当前main最终SHA用Git查询，避免自引用。
- 下一建议为H2-C01离线只读领域契约校验子能力，复用22个参考v1.1 Schema及原validate.py，依赖及原26项基线已具备；不机械沿用此前scope-audit离线复核或旧批次计划。独立探针确认畸形嵌套类型崩溃、重复YAML键被接受、根外软链接被读取，须在维护适配层处理，原件不改。
- 推荐来源、拟申请允许路径、问题与验收详见docs/restoration/NEXT_CAPABILITY_RECOMMENDATION.md。本建议保持PROPOSED，未实施、未批准，不改变30类能力接入事实；未自动部署Gate/修改保护规则，未迁移数据库或改变UIM。


## 已确认事实

2026-11-28 接管：仓库从 MAEF-core-v0.1.0.bundle 恢复，原始提交 09c9c8f0e6d973214b873b6fb6feea8b519e6bad 与 v0.1.0 保留。工程 `/Users/zwd/work/project/maef`，origin `git@github.com:zwdjoin/maef.git`，main。接管文档为标签之后的增量提交；当前 SHA 用 `git rev-parse HEAD` 获取，避免自引用。

Python 3.11.17 + .venv 已安装 maef-core 0.1.0。15 项单元测试全部通过，CLI/依赖/隔离配置与 SQLite 检查通过。原始输出在 quality/reports/takeover-2026-11-28/commands.json。CI 云端执行、真实 Runner、可信审批和 UIM 兼容性须分别核验。未修改 UIM。

## 下一会话读取与行动

1. 读 AGENTS.md、CONTEXT.md、PROJECT_STATUS.md、本文件，再检查 `git status --short --branch`、origin、HEAD 与远程关系。
2. 读 docs/verification/TAKEOVER_2026-11-28.md、HISTORICAL_ASSETS.md 和 management/tasks/TAKEOVER_AND_BACKLOG.md。
3. 首先 HIST-001：隔离验证历史 P2.5 与 Skill，形成能力/API/Schema/来源差异表和候选 ADR，避免重复开发。不得直接替换本仓库实现。
4. ChatGPT 负责需求、架构、决策及评审；Codex 负责实施、测试、分析和交付。候选计划不是生产基线批准；原有标签不移动。
5. 后续按 P0 知识恢复、P1 需求治理、P2 协调恢复、P3 质量与持续改进推进；UIM 升级须独立 worktree 验证及授权。本次没有批准 UIM 配置变更。
6. 重要成果更新本文件和 PROJECT_STATUS.md，保留真实命令/退出码并中文提交。

## 可直接发给 MAEF ChatGPT 的摘要

MAEF 已从完整 Core v0.1.0 Bundle 恢复到独立仓库，保留原始提交和正式标签。当前原型的 15 项测试、CLI 与隔离配置检查通过，不能据此宣称生产批准或 UIM 验收通过。知识、状态机、租约与上下文具备基础实现；需求管理、可信审批/基线、自动协调、完整质量门禁和真实 Runner 尚待完善。历史 /Users/zwd/Downloads/maef_core_p2_5 含 Coordinator、签名治理、QualityGate 与 SessionBridge，原生 Skill v2.1 也已找到，但未迁入。请先评审 HIST-001 复用/迁移差异，再细化 P0–P3 候选需求与验收；不要要求重复实现已有历史能力或直接改动 UIM。正式事实请以 main 最新提交、核验报告及原始测试证据为准。

## Git 交付确认

首轮交付提交 `30d0b4eab15fca939493518f33bed6d344f410d7` 已成功原子推送到 origin/main；原 v0.1.0 标签同步成功，远程标签对象及解引用提交与 Bundle 一致。首轮推送后工作区干净，HEAD 与 origin/main 差异为 0/0，记录见 `quality/reports/takeover-2026-11-28/git-delivery.json`。本条和交付证据作为后续文档提交推送；最终 SHA 以 `git rev-parse HEAD` 和远程复查为准。GitHub 云端 CI 结果尚未核验。

## HIST-002 第一批恢复最新交接（2026-11-29）

本轮已获用户明确授权恢复原始历史实现并创建main PR，覆盖之前“只准备文档”的阶段范围；不代表批准总体架构或生产使用。integration/hist-002-batch1从origin/main 14e5239建立，按文件取00241c9所需台账和评审资料，没有merge两个评审分支。HIST-001/HIST-002原提交及正式标签保留。

优先读historical/README.md、docs/restoration/BATCH1.md、batch1-capabilities.yaml和quality/reports/hist-002-batch1/final-results.json。原件248文件对应389来源，原结构/字节/摘要保留，别名覆盖Bridge重复包，v3.2/v3.3均在。许可未知/第三方依赖范围见NOTICE，不给历史文件补写MIT。

本轮适用套件全部实际通过（15/49/26/9/3/5，main与候选各15），Native执行语法/空模板验证不算Python套件。首次main烟测的设施失败和修正checkout后的结果分别保留。原件未修复、无补丁；默认CLI/core仍0.1.0，历史未激活，不改UIM/DB。

后续不要把“原件已恢复”写成“运行能力已接入”。建议第二批H2-C16只读scope-audit：复用保护基线Task-ID与Git diff范围检查，小适配/新显式子命令/真实Git负向夹具；不接Coordinator/签名/数据库，不改默认现有行为，不以scope PASS代替人审或业务验收。PR尚待用户评审，禁止自动合并或发布。

第一批审查PR已创建：https://github.com/zwdjoin/maef/pull/1 ，base main，head integration/hist-002-batch1，尚未合并。创建时交付提交49e8eb100e8fa82f0abec1ea207b02807f77e824，随后仅记录交接和排期；最新SHA以Git/PR查询为准。第二批范围仅H2-C16只读scope-audit，其余29类不随该PR运行接入。

## 第二批最新交接（2026-11-29，覆盖上文旧阶段状态）

PR #1 已在核查前合并，获批 head bd33e26fba3637feaae991d6e0b653b16d5248d0 与 main 合并提交 a2a28264b411df91730658dfc13cca222a476b0a 已核对；检查8项成功、没有 configured required checks、评审无阻断。本轮只同步 main 并创建 feature/project-scope-audit，不再次合并。标签和第一批集成分支仍在远端。

先读 docs/restoration/BATCH2.md、docs/contracts/SCOPE_AUDIT.md、docs/restoration/batch2-capabilities.yaml、quality/reports/scope-audit-batch2/results.json 与 commands.json，再核对 Git/PR 最新 head。旧 batch1 矩阵保持快照，通过第二批30行增量明确仅 H2-C16 有运行接入。src/maef/scope_audit.py 是历史 policy_gate 的受维护只读适配，原件未改；任务从 base SHA 读取，比较唯一 merge-base..head，重命名检查 D/A 两端。PASS 仅范围相符，approved 字符串不验证身份、人审、测试或业务批准。

历史校验默认仍核对原件/来源/安装/发现；--batch1-core-baseline 只用于旧冻结核心，当前功能开发后失败是预期，禁止更新摘要遮掩。真实 Git 验收含脏树和 .git 全文件前后内容/模式/mtime一致；首轮重命名夹具错误原输出保留，最终命令和CI另看本批证据。

本轮未接数据库/Coordinator/签名/UIM，不批准ADR或生产，不自动合并第二批。下一候选是离线 scope-audit 证据复核（明确可信外部期望 SHA，再只读重算，不能把 JSON 当批准证明），需后续单独确定范围。当前下一步先评审第二批 PR 的比较语义、治理路径清单及 fnmatch 跨目录语义，再决定合并；不能重新把第一批历史恢复当未完成开发。

本地最终实测：原核心15、完整46（范围25+设施6）通过；默认pytest只发现46，环境/CLI/历史完整性通过。云端CI以第二批PR最新head检查为准。


第二批正式评审入口：https://github.com/zwdjoin/maef/pull/2 ，base main，head feature/project-scope-audit，保持 OPEN，不自动合并。功能提交 857645f5941ca5ba0d94464c3303d7a23fc91907 的 push/PR 共8项云端检查全部成功（Python3.11/3.12/3.13+文档）；原始证据 quality/reports/scope-audit-batch2/ci-implementation-857645f.json。后续本次交接提交仅记录交付证据，最新 head 和检查按 PR 查询，避免自引用SHA。main仍为第一批合并提交a2a28264b411df91730658dfc13cca222a476b0a；第一批分支和v0.1.0保留。

最终b95ce195d727c62048911727793842c11ea127fd维护回归176项、38 subtests通过，专项29通过；准确SHA独立复审无阻断，真实wheel源码外验证通过。账本新增本轮ID，保留旧任务历史，revision4。
