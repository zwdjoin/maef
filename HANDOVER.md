# MAEF 跨会话交接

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

## HIST-001 最新交接（2026-11-28）

此前“历史未重新测试”属于接管时状态，本轮已更新：当前15项、历史隔离49项和contracts26项全部通过；基线云端两项CI核验success。分支 `review/hist-001-reuse-migration`，起点main `14e5239dec0342e752e1aaddc84c33e204530828`；最终评审提交以 `git rev-parse HEAD` 获取，不自动合并main、不移动标签。

本轮仅新增评审、探针与证据，未改运行源码、契约、UIM或历史原件。17能力矩阵建议KEEP现有知识生命周期、ADAPT历史确定性执行/治理、MERGE桥接/上下文与反馈；不整体替换，不重复重写。10项ADR和迁移设计全部PROPOSED。

注意已确认H-01历史通用状态API无签名完成旁路（需要库/DB权限）、C-01无token转VERIFYING、C-02VERIFYING过期恢复缺口、C-03孤立知识漏检；全部是后续验收约束，不因已有测试通过而忽略。Runner只真实probe、sandbox_attested=false；原生角色仅语法验证。真实P1库、生产恢复和UIM兼容尚未验证。

下一会话先读本轮评审报告、矩阵、迁移设计和 management/tasks/HIST-001-P0-P3候选计划.md，再查看 quality/reports/HIST-001/validation.json 与 probes.py。ChatGPT先评审ADR-01/02和REQ-HIST-P0-01检测语义；最小开发仅增加知识只读对账及负向测试，不自动修复数据、不升级DB、不接触UIM。

可直接交给MAEF ChatGPT：HIST-001评审成果已在独立分支纳入Git；历史P2.5与Skill原件完整，wheel42个包文件一致，但开发manifest不是真实发布证明。15+49+26测试均实际通过，仍确认四个测试未覆盖的治理/恢复缺陷。请审阅17能力矩阵、十项PROPOSED ADR和迁移设计，决定权威边界、知识/桥接分层、签名/质量可信边界、原生委派与Runner职责、无损迁移及UIM升级策略。建议先批准P0-01只读对账检测契约，再开展最小实现；不要将本次评审视为迁移或生产批准。

## 正式评审资料交接

入口：docs/research/REVIEW_INDEX.md。HIST-001源提交为13306414b8d9a942dd577ba19166375b8ff749af；索引内十项ADR按此提交逐字摘录并附完整路径/固定链接/SHA256。源提交远程和两项CI已核验成功。承载本轮新增资料的提交与源提交不同，以 `git log -1 --format=%H -- docs/research/REVIEW_INDEX.md` 获取。

P0-01此前没有完整独立契约，只有任务范围提案；docs/research/HIST-001-P0-01-只读知识对账契约草案.md是本次新补充的PROPOSED文档，完整原文亦在索引附录B。先评审ADR-01/02相关条款与ADR-08/09边界引用，再裁决Q-01～07。尤其选择静止快照端到端只读、纯函数只读或在线检查；现有CLI可写Store使仅修改reconcile无法保证全程只读。

所有原ADR保持未批准，P0-01未实施，本轮未重跑15/49/26测试或探针，也未修复既有缺陷。下一会话只进行正式评审/资料修订；即使接受契约，也须单独明确实施授权、允许路径与验收后才能开发。不得将本次资料准备解释为历史代码迁移、生产使用或UIM升级批准。源代码、现有核心契约和UIM均未改动。

## 本轮最新交接：证据复核与可执行契约

优先读REVIEW_INDEX.md的“本轮更新入口”、docs/research/HIST-001-证据复核与验收边界.md、docs/decisions/HIST-001-ADR评审意见.md、P0契约第10～15节与management/tasks/HIST-001-分阶段执行计划.md。原ADR保持PROPOSED，原文仍绑定13306414；本轮起点97766e6，最新交付提交用git实时查询。

本轮15/49/26实际重跑成功，不是仅引用旧总结；四个缺陷仍在。新探针C-04显示direct API CRLF换行误判；source_ref未写正文，不能保证仅Git文件无损重建全部来源/批准。逐能力定位和实际命令在quality/reports/HIST-001/recheck/，包含只读SQLite原语探针的明确局限。

ADR建议：02/08接受建议，01/03/04/05/07/09修订后接受建议，06/10暂缓建议；全部非正式批准。P0 v2以静止快照/独立audit入口/显式预算/legacy+raw双摘要为推荐，19族33场景尚未实施。用户需裁决最小包：限定01/02及08/09边界、只读入口/兼容策略、全量关系/换行歧义策略，并另行授权核心实施范围。

不用将全部工作暂停等待批准：EVID-04容量/queued过期合成探针和DESIGN-03预期样例夹具可立即在隔离目录开展，不能调用真实模型或访问UIM。核心I01～I04分别列了具体依赖和未来验证命令，不要求06/10先获批。OS只读挂载/写调用审计仍未执行，不能把原语探针或哈希不变称端到端无写验收。本轮没有核心修改/历史迁移/合并/发布。

## HIST-002 最新交接（覆盖上轮下一任务优先级）

用户明确先完整恢复历史成果，不先做EVID-04或围绕原型新增开发。本轮起点3a7662abf17d6060a03a0462a18547914040c31c，分支review/hist-002-asset-recovery；attach六包389文件均已全文读取/索引，200独立内容、30类能力。最终提交以Git交付为准。

先读HIST-002对账/全量台账/能力矩阵和management/tasks/HIST-002-恢复优先开发计划.md，证据quality/reports/HIST-002/含每包/member完整摘要、15对包关系、重复组、逐文件语义索引及当前对照。临时展开路径不是唯一来源，可用ZIP+member+hash重建。

Fix是Bridge包严格增量（141相同+2件）；P2.5原141件和Native29件匹配旧Downloads。v3.2/v3.3互不包含，需保留managed升级/GitHub门禁/指标与六控制/RCA等不同成果；Native/policy不是Core替代品。完整Schema、原工具/运维/角色/测试也要恢复，不能只挑原型能用的代码。

本轮只登记和改计划，历史源码尚未合入src，批准状态不变。新包测试未跑，旧49/26属同源历史证据；v3.2/v3.3/policy有3/5/9测试源，不是通过数。下一优先B1/B2/B4隔离原件纳入、固定来源，再按家族基线验证和最小修复/适配，最后确认残余缺口。六包未含真实旧业务库/生产来源/UIM专属验收材料，只作限定缺失，不否认其他历史来源可能存在。

可交给MAEF ChatGPT：HIST-002已将attach六包逐件对账并重排恢复计划；请以30能力矩阵及原件台账评估分批纳入，不以Core v0.1.0为全部历史基线。先保留历史代码/契约/配置/测试/文档，再做复用、适配与最小修复；不要重复造已有模块或用v3.3名称覆盖v3.2。静态读取/样例批准不是实际验收；十项ADR仍待批准，EVID-04/P0实施后置，UIM未改、版本未发布。
