# G1 · MAEF 现状、证据和取舍

2026-12-16 UTC 只读审计。入口见[实施设计](../architecture/MAEF_V04_DESIGN.md)，验收编号见[验证方案](../verification/MAEF_V04_ACCEPTANCE.md)。结论只覆盖下列版本、样本和接口。历史 PASS 仅证明当时的相应断言。未改 Issue 或其他项目。

## 基线及权威性

- zwdjoin/maef，Linux，Git 2.56.1，Python 3.12.14。origin/main 与初始 work 同为 `993d2adfc8bbc650abe25eb4f0358242bd8ffc6c`（#116），仅一个 worktree，干净，无 stash。规划 [#118](https://github.com/zwdjoin/maef/pull/118) 为 draft，base 同上，head [f95dd74](https://github.com/zwdjoin/maef/blob/f95dd742fadb7048c905b3bc1a91e03ad23c8a80/docs/roadmap/MAEF_V04_OPTIMIZATION_BACKLOG.md)。读取正文、完整差异、讨论时间线（空）、11 提交及 Git 文件，唯一路径，509 行，SHA256 `28545032f81c8e60e9966575a0cd4e1ecc186da62d2991eeb9307ed19e4534db`。初版至末版删行只涉及总述和标题，原任务留存。PR 描述仍说 12 项，以正文后续补充为准。
- Python 包、sync.json、源码入口为 0.3.28，要求 Python ≥3.11。PATH 未发现 maef，使用 PYTHONPATH=src python -B -m maef --help 已见 11 组命令。verify_skill_sync.py PASS，分发审计 INSPECTED。**本会话通过云端 Skill 读取的 sync.json 为 0.2.3**，入口仍内联多段 Git、沟通与需求细则。宿主文件扫描不能证明云插件优先级，读取这个副本也不能证明客户端已自动采用主线。先对齐实验来源，避免把旧分发开销归给新路由。
- 根 AGENTS.md 1953 B，仓库 SKILL.md 4152 B，13 个 references 连入口共 89351 B，progress.md 21997 B。普通 Bug 显式读取根、入口、task-routing 合计 9144 B（不含任务内容）。quality/reports/p0-rule-loading/validation.md 曾报 0.3.3 为 9822 B、两个异版副本。字节仅用于定位，不能推算模型输入。#71 后续 #106–108 已去矩阵重复、断环并恢复 communication 路由，0.3.23 报 359 测试及 62 子测试通过，未测加载效果。
- CI 见 .github/workflows/{ci,doc-check}.yml，push 只匹配 main，PR 不限目标。#118 [Python run](https://github.com/zwdjoin/maef/actions/runs/49820627118) 三项 contracts 成功，base 3.11 在版本步失败，另两项 base 取消，Docs 49820627139 成功。以两个精确 SHA 执行 scripts/verify_skill_sync.py --check-version-transition --base-ref BASE --head-ref HEAD 返回 FAIL，两边均 0.3.28。当前 main 的 run 查询无返回，不能据此宣称绿灯。规则见该脚本 version_transition，普通变更 PR 含纯文档都要求一次 PATCH，历史特例不可套用。

## 能力判断

|能力与定位（相对仓库）|证据和判断|保留或处理|
|---|---|---|
|启动、授权与需求，.agents/policies/approval.md、references/{startup,requirements,project-bootstrap}、src/maef/requirements.py|已验证格式检查，阶段继承和同 PR 追溯已有规则（#58/#59，quality/reports/issue-58-59）。check_registry 只查字段，progress.py:3851 authenticated=False。实际连续交付未证|保留项目权威，补受控路径判断与反例，禁以 APPROVED、Issue 标签或 READY 替代授权|
|任务与执行，tasks.py、storage.py、progress.py|已验证 lease、过期恢复等 TaskTests。正式 SQLite 任务与文件协调快照语义不同。#119 报告过被凭据阻塞，但首次暂停的原始现场未知|保留并发约束，按操作区分凭据，复用原生独立执行。无统一调度改造|
|知识、反馈、上下文，knowledge.py、feedback.py、context.py、templates/CHAT_ARCHIVE.md|已有实现，历史和当前建议需区分。#75 的 #104、知识捕获 #105 尚开放，未验证独立盲接手|不重复整合在审 CLI。资料归 Git，记录批准来源，避免第二份事实|
|短路径、协作、汇报，.agents/roles/{coordinator,knowledge,reviewer}.md、workflows/simple-standard-strict.md、templates/{CODEX_START_PROMPT,CHATGPT_PROJECT_INSTRUCTIONS}.md|规则存在，工作流已引用 startup，角色引用 agent-contract。启动模板重复分支操作，长云入口重复用户沟通。未证三模型按需触发|模板只指向关键规则并保留启动安全提示。取消机械角色分配，与宿主原生委派、沙箱、Goals 重叠部分只做映射|
|恢复，progress.py recover、_active_summary_pr_status、_task_pr_candidates|#60/#64 增量及历史证据、#94/#95 摘要与候选见 quality/reports/issue-60-64、docs/reports/issue-{94,95}-integration。#48 评论 #100 仍部分通过，后续 #102/#103 在 [报告末节](issue-48-final-acceptance/report.md) 已实测识别当前阶段旧状态且未写两仓。Issue 仍 open|复用，不重做标题匹配。#117 无任务的合并点仍缺反查。摘要过时按范围对账|
|验证，progress.py _verification_basis/_test_evidence、cli.py、tests/test_progress.py|#74 已分离最大写集，#113 保留新周期历史，#112 经 #115/#116 提供有界只读任务查询及 UTF-8 修正。专项回归见下。跨评审语义复用效果未知|保留不可变证据，按相关输入失效，单独核验 CI 和评审|
|契约、候选证据及范围，contract_validation.py、candidate_evidence.py、scope_audit.py|有 contracts 可选依赖、tests/test_{contract_validation,candidate_evidence,scope_audit}.py 和历史 quality/reports/contract-validation。当前专项未复跑，格式通过不证明需求正确|复用确定性检查，语义和可用性由真实场景检验|
|分发、安装，deployment.py、reference_review.py、scripts/{package_skill_plugin,verify_skill_sync}.py|#81 有分发诊断，本轮源摘要通过。#111 部分缺陷，不能证明旧锁可回退|保留预览、锁和恢复。先测旧锁，单独处理缺陷|
|Git、CI、评审|#49/#54/#56/#72 已有命名、状态和证据规则，原生 PR、Actions 可代替手抄状态。实际持续合并保护、自动删分支和命名设置未知|复用 git-and-quality，停止无内容的状态补记，保留精确提交门禁|
|用量及模型|可见接口见下。src、skills、templates、.agents 未检出三模型名称绑定。未发现已交付的 MAEF 统一行为统计或宿主自动切换实现|保留只读证据，#70 暂缓，重复建设调度器、监控及缓存无依据|

## 复核与故障证据

1. 在上述干净源码运行 `PYTHONPATH=src:tests python -B -m unittest test_maef.TaskTests test_maef.RequirementTests`，8 项 OK。另以相同入口运行 test_progress.ProgressTests 下 test_project_status_current_phase_checkpoint_reports_merged_pr_staleness、test_checkpoint_missing_object_or_unrelated_merge_stays_unknown、test_allowed_paths_do_not_determine_verification_applicability、test_squash_merge_does_not_claim_checkpoint_is_merge_ancestor、test_unavailable_pr_query_keeps_current_handover_and_checkpoint_unknown，5 项 OK。当前 Python 无 pytest，本次未跑全套、打包或用户模型实验。
2. [#117](https://github.com/zwdjoin/maef/issues/117) 历史 0.3.25、revision 9、#51 merge b618a5e。当前 progress.py:2534–2574、3718–3759，把该完整 SHA 同时放入 checkpoint.head_commit 和 origin/main，空任务、空 next_action，合成 AVAILABLE 查询含唯一 MERGED #51 同 SHA、base main，直接调用 _checkpoint_pr_consistency，实得 UNKNOWN / NO_EXPLICIT_PR_REFERENCE_FOR_CHECKPOINT、空候选。函数在验证对象前就返回。仅复现诊断分支，未重跑远端全流程。#95 的 implementation_commit 反查不能覆盖此输入。
3. [#111](https://github.com/zwdjoin/maef/issues/111) 0.3.25 报退出 2。当前 deployment.py:134–156,236 接受两套集合，reference_review.py:47–53,92,128–131 默认读取与锁集合不一致。首次用相对临时根触发路径保护，改用绝对临时空根比较，legacy 比默认多 engineering 下 project、maef_adapter、framework.lock、baseline.lock、source_manifest 五个 yaml。可解释键缺失或恢复比较失败，未操作真实锁，未完成端到端复现。
4. [#119](https://github.com/zwdjoin/maef/issues/119) 只作框架回归依据。[#53](https://github.com/zwdjoin/uim/pull/53) f613549，merge 6ee3eac，契约摘要 a9d32ba5…，明确 19/10 条最大写集、独立顺序、14 天与阶段上限。引用存在不能注销，实例仅 STOPPED 后可释放。[#57](https://github.com/zwdjoin/uim/pull/57) 4c25ff9 基于该 merge，注销调用 runtime_registry_mutable(r,0)，关闭要求 STOPPED 且空。故停前引用阻注销，停后即便释放也无法注销。#57 只实现 Provider，报告 Debug、ASan/LSan、UBSan 各 28/28 及精确 Head 评审，未证明组合清理。其正文已明示局部授权例外且无正式凭据。不能反推历史硬边界可越过，追加批准具有依据。可减少的是未来已覆盖事项的重复请示。原始审批次数、等待、CAP 联跑结果未知。仅静态核对，无产品修改或产品方案。

## 分支与未交付成果

创建前 git ls-remote --heads 共 16 个，fetch 后相对 main 用 rev-list、git cherry 和开放 PR 对照。没有可用优化集成分支，按本次明确例外从 main 建 develop/v0.4-optimization，原 work 留存。括号为 main 不可达提交数，不代表独有文件数。

- 保留 main、docs/v04-optimization-backlog(11) #118、docs/issue-75-phase-a(4) #104、feature/d1-knowledge-contract-capture(7) #105。#104 的 237805a 含状态架构归档、报告及盲测计划，原聊天不全、阶段 B 未启动。#105 的 3a14798 涉及 knowledge、storage、CLI、Skill、测试，后续先做冲突核对。
- 条件清理候选 design/native-codex-skill-20261129、review/autonomous-development-loop（均 0）。docs/deduplicate-rule-index(2) 两条 git cherry 均为等价补丁，仍须核验 PR、引用和证据。未经另批均保留。
- 待核实 audit/pr7-merge-20261129(1)、audit/skill-main-merge-20261129(1)、codex/issue-58-auth-lifecycle-validation(2)、docs/framework-closure-audit-20261207(1)、docs/issue-94-95-recovery-gap-analysis(1)、docs/progress-v1-object-recovery(1)、docs/record-p1-remediation(3)、review/hist-001-reuse-migration(3)、review/hist-002-asset-recovery(4)。0ffe318 的 docs/reports/ISSUE_58_AUTH_LIFECYCLE_2026-12.md 及 A–F 合成样本指出授权引用不能认证，报告当时建议开放，实时 #58 已关。保留原件，勿照抄历史状态。audit/review 等旧前缀不追溯改名。存在合并后单独归档和补丁重复，不能据此断定创建动机或其他设备无未推送成果。

## 宿主与成本基线

本机 codex-cli 0.172.0-alpha.2，features list 显示 goals stable true、multi_agent deprecated true、multi_agent_v2 stable false。当前云会话有目标设置/停止、原生委派与只读 GitHub 查询接口，未创建目标或子 Agent。沙箱与宿主审批独立。未实测后台续跑、异常重启、自动额度恢复、独立 Reviewer 可用性或模型切换。

用 codex app-server generate-json-schema 在工作区临时目录核对 v2/ThreadTokenUsageUpdatedNotification.json，含 threadId、turnId、tokenUsage.last/total、modelContextWindow 和 inputTokens、cachedInputTokens、outputTokens、reasoningOutputTokens、totalTokens。该通知未列 cache write、任务、活动或子 Agent 汇总关系。当前用户目录未见 sessions/archived_sessions，云端未暴露可对账的本轮真实事件，协议存在不证明实际可采集。

只读外部证据限 MAEF 兼容风险。默认分支 sync.json 的 Git blob 前缀分别为 UIM 9c79dfa（0.3.25，锁 fc58e93 同版）、IMU Analyzer 2fdc7cc（0.2.3）。AECC README b27c7dc 声明固定 CLI 0.3.28。以上实际运行路径、进程版本、加载顺序、配置及记录前后差异均未知。共享 PATH、全局插件、缓存、账户额度和 CPU 均可能串扰。

[既有采集证据](https://github.com/zwdjoin/aecc/pull/12) dbf5d1f 记录 0.166.0 两个真实单次 CLI 样本，turn.completed 取累计 total，resume 多轮未证。README 描述登记与白名单、App Server 状态、CLI 安全快照、按 Session 固定真实来源、冻结回退高水位和首次归属，离线只补最新快照，时间筛选不是区间增量。可复用去重与缺失处理，不能推出动作级精确数据。未运行任何外部应用。

[#71](https://github.com/zwdjoin/maef/issues/71) 的 #69 从首可靠时间至合并 26分33秒，PR 至合并 7分57秒，状态补记令检查达 3×7、评审 2 次。#72 一个实现提交，零状态提交，2×7、评审 1 次，PR 至合并 4分29秒，至 main CI 完成 5分24秒。窗口与复杂度不同，仅可证明少一次补记链。授权至交付、活跃时间、人工介入、重复读/恢复、真实 Token、三模型分别的需求遗漏和返工均缺可比基线。G1 的证据缺口保留到验证表，不据此宣称效率或兼容达标。
