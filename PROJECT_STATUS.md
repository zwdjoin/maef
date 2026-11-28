# MAEF 项目状态

更新：2026-11-28。Core v0.1.0 Bootstrap / CANDIDATE / NOT PRODUCTION APPROVED。

- 已从完整 Bundle 安全恢复 main、原始提交与 v0.1.0 附注标签；origin 已配置为 git@github.com:zwdjoin/maef.git。
- 已在 Python 3.11.17 独立 .venv 安装；现有全部 15 项自动化测试通过，CLI、依赖和隔离配置/数据库检查通过。证据：quality/reports/takeover-2026-11-28/commands.json。
- 已建立管理入口、中文协作规则及交接协议；根目录与管理文档纳入本轮提交。最终本地/远程提交一致性以交付时 Git 复查为准。
- 基础知识流程、任务状态机、租约/fencing、有界上下文已编码；Outbox、审批、会话和适配为部分实现。需求管理器、运行时 Coordinator、可信基线、真实 Runner 及独立质量门禁未完成。
- UIM 仅只读核对历史适配/报告；未改动其源码、Git 或状态，不宣称 M0 通过。
- 已定位历史 P2.5 与原生 Skill；尚未迁入或重新测试。后续先 HIST-001 复用核对，再按 P0 知识/P1 治理/P2 执行/P3 质量推进；兼容与升级贯穿全程。

详细能力和验证边界：docs/verification/TAKEOVER_2026-11-28.md。
管理入口：management/README.md；下一阶段候选任务：management/tasks/TAKEOVER_AND_BACKLOG.md。

## Git 交付确认

首轮交付提交 `30d0b4eab15fca939493518f33bed6d344f410d7` 已成功原子推送到 origin/main；原 v0.1.0 标签同步成功，远程标签对象及解引用提交与 Bundle 一致。首轮推送后工作区干净，HEAD 与 origin/main 差异为 0/0，记录见 `quality/reports/takeover-2026-11-28/git-delivery.json`。本条和交付证据作为后续文档提交推送；最终 SHA 以 `git rev-parse HEAD` 和远程复查为准。GitHub 云端 CI 结果尚未核验。

## HIST-001 评审更新（2026-11-28）

- 已在独立 `review/hist-001-reuse-migration` 分支完成历史复用评审交付；与 main 已知基线相同起点，不自动合并。所有新ADR、迁移设计与后续需求均为 PROPOSED，尚未批准实施。
- 本轮重新执行：当前15项测试通过，历史P2.5隔离副本Core/P2/Bridge 49项通过、contracts 26项通过；7个Skill TOML可解析。基线两项GitHub CI已实际核验success，补充此前“未核验”的记录。
- 独立探针确认H-01通用Store完成旁路、C-01无token转VERIFYING、C-02该状态过期无法recover、C-03知识对账漏检孤立文件。已有测试通过不抵消这些缺陷，历史执行域迁移/生产批准不能放行。
- 历史wheel与源码42个包文件一致，原件散列复核不变；P1/P2仅能在P2.5快照内核验，没有独立发布历史/真实旧库升级证明。未安装Skill、未运行真实Codex任务、未修改UIM和框架运行源码。
- 成果入口：docs/research/HIST-001-历史能力复用评审.md、HIST-001-capability-matrix.yaml（17能力）、docs/architecture/历史框架迁移设计.md、10项ADR-HIST-001草案；证据 quality/reports/HIST-001/。
- 下一步：ChatGPT评审相关决策和需求；最小任务P0-01仅知识只读对账和负向回归，待检测契约确认后实施。完整候选计划 management/tasks/HIST-001-P0-P3候选计划.md。

## HIST-001 正式评审资料准备

- 已为源提交 `13306414b8d9a942dd577ba19166375b8ff749af` 建立 docs/research/REVIEW_INDEX.md，包含十项ADR原文/完整路径/固定提交引用、17能力矩阵入口、探针复现及历史实际输出和裁决清单。
- 已实际核验该源提交远程推送与两项CI均success。P0-01在源提交只有任务提案；本次新增独立完整PROPOSED契约草案，未追认为已批准规范。
- 新草案明确输入/输出/错误/报告状态/只读边界/验收及依赖；现有Store构造器可写是端到端只读范围必须裁决的问题。七组Q项及十项ADR均待正式评审，无实施授权。
- 本轮仅资料准备；未重跑既有测试或探针，原15/49/26结果仍是HIST-001源提交证据。已进行原文摘录、摘要、引用及改动范围检查；未修改运行源码、冻结契约、UIM或正式标签。
