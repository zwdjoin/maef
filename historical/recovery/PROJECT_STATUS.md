## 当前阶段
<!-- maef:historical -->

研发组织与恢复入口整改，以 main `2a07ffb` 为起点。完成条件为规则按需可达、旧入口和证据保留、回归与分发校验通过并满足集成门禁。范围限框架，外部项目仅只读审计与方案，不含发布。历史批次的授权与等待状态仅供追溯。

## 当前持续研发批次（2026-12-25）
<!-- maef:historical -->

- 维护者正式采纳 #140 统一架构总设计 v1.0，并授权持续实施 #143、#144、#147、#148；范围不含其他 Issue、消费项目、发布、数据库迁移或仓库保护变更。Skill activation UNKNOWN；权威规则已读取并遵守，不声称宿主激活。
- #143 由 PR [#150](https://github.com/zwdjoin/maef/pull/150) 合入 main `5f731020d14cf7536dffa06be968e7346d6999fb`；最终 PR head `30c180f2d96260dfe00d66be37cac06c730c025b` 是 merge commit 第二父提交且为 main 祖先。PR 与合并后 main CI 成功，独立技术 Review PASS。保留的限制是 Progress 证据与 SQLite 提交间存在跨存储 TOCTOU。
- #144 由 PR [#151](https://github.com/zwdjoin/maef/pull/151) 以 Merge Commit `4378efa6184eb451225a81ccdc1b4afc7fd7cca6` 合入；PR head `18516d129793611d8e1ba3dabb3e7d5b262b608f` 为第二父提交并已验证是 main 祖先。PR 的 7 个检查和 main run 528 的 Python CI/Docs 均 SUCCESS；独立 Review PASS。Python 3.12 本地完整测试 512 passed、168 subtests。拒绝的调用不会写 Runtime event/outbox；调用方/宿主日志负责保留拒绝事实。Issue #144 已按完成条件关闭。
- #147 PR [#152](https://github.com/zwdjoin/maef/pull/152) 已以 Merge Commit 合入 main `dd231d518376c660083571bca0f4bc0c74d33ab6`；PR head `640e58414bc8d0508f6b8c0f67fc8322368a5baf` 为第二父且是 main 祖先。PR 七项 CI、合并后 main Python CI 和 Docs CI 全 SUCCESS。实现证据 head `0af24c2d35f6c23750e7095351fd294f4f205730` 本地 full pytest 518 passed、201 subtests，Skill sync/environment/history/version/wheel/diff 检查 PASS。独立技术评审对最终 head 无剩余发现；正式 GitHub Review submissions 为空。Issue #147 已关闭，版本 0.5.11。
- #148 由 PR [#153](https://github.com/zwdjoin/maef/pull/153) 以 Merge Commit `f8d98bff26207949f1689faf3371567761d74330` 合入 main；PR head `040984b2a797c45368aaa69ebcaf2bb3c8b37ec7` 是第二父且为 main 祖先。PR 的 7 项检查及合并后 main Python CI run `51638658884` / Docs CI run `51638658906` 全 SUCCESS。独立技术 Review 绑定精确 head 并 PASS。实现 head `d6acb56d555d543d44ecac6aaa8fd27f2dede577` full pytest 525 passed、222 subtests；Issue 定向测试 7 passed、21 subtests。Skill sync、version transition 0.5.11→0.5.12、environment verifier、wheel payload audit、diff check PASS；wheel SHA-256 `8ae23591a012237d49baab8f25e0eb9cc046f0b4c0a47ffc4ecf65442375149a`。Issue #148 已关闭。
- #148 的验收 #10 在 PR [#142](https://github.com/zwdjoin/maef/pull/142) 上完成只读端到端审查：独立 Reviewer task `/root/review_issue143` 对 head `d661ae28da2ed0807a1e990d693e2d5d10802dcd`、base `85ab288c1509ae0eb78c38b2039b054ad28a8846` 给出技术 PASS，6 个 Python CI job + Docs 成功；task 与 Developer task `/root` 不同，session ID UNKNOWN。`zwdjoin` 同时是 PR 作者与当前 GitHub login，review ID `6495347566` 是作者 COMMENTED；非作者 formal approval PENDING。branch protection review API 403，规则 UNKNOWN；PR #142 保持 Draft/OPEN 且基于旧 main，未修改、未尝试 APPROVE。该等待不代表 #148 产品交付缺失。`.maef/progress.json` revision 11 INVALID（历史 Git objects 缺失），未迁移/覆盖。
- #148 验收 #10 使用 PR [#142](https://github.com/zwdjoin/maef/pull/142) 进行只读端到端审查。独立 Reviewer task `/root/review_issue143` 对 head `d661ae28da2ed0807a1e990d693e2d5d10802dcd`、base `85ab288c1509ae0eb78c38b2039b054ad28a8846` 给出技术 PASS，并检查 CI（六个 Python job + Docs 均成功）与 Skill/Plugin/wheel/ZIP/provenance；Reviewer task 与 Developer task `/root` 不同，host session ID UNKNOWN。GitHub author 与当前登录均为 `zwdjoin`，Review ID `6495347566` 是 COMMENTED；无非作者身份，正式审批 PENDING。分支保护 review API 返回 403、策略 UNKNOWN；PR #142 仍 Draft/OPEN 且基于旧 main，未修改、未尝试 APPROVE。`.maef/progress.json` revision 11 INVALID（历史 Git objects 缺失），保留不迁移/覆盖；有效检查点由 HANDOVER 与 PROJECT_STATUS 保存。

## 历史状态（2026-12-08 及以前）

## 当前状态（2026-12-08：PR #100 已集成；Issue #48 保持待验证）
<!-- maef:historical -->

- PR [#100](https://github.com/zwdjoin/maef/pull/100) 以 Merge Commit `0a55933d22194e496468733562597d73db305f84` 合入；PR 最终 Head `9927771f28fde8cb01828c2ae35a5af09350c223` 是 `main` 祖先，合并提交有两个父提交。当前 main 为 `0a55933d22194e496468733562597d73db305f84`，版本 0.3.17。PR 的 7 项必需 CI 和合并后 Python CI、Docs CI 均成功。
- PR #100 最终 Head 的独立只读技术评审为 PASS，无阻断；评审记录明确不是 GitHub 账户审批。GitHub Review submissions 为空；普通 Merge Commit 执行成功，未传入绕过参数。分支保护查询 API 对当前集成身份返回 403，因此不推断具体保护配置。
- 对两个真实消费项目执行合并后 main 的只读恢复探针：发现当前 HANDOVER 的已合并 PR 描述过期、主线 checkpoint 过期或关联未知；任务阶段和正式验收未被自动提升。详细 PR/Head/Merge 事实、状态及文件哈希见 [`Issue #48 最终验收报告`](../../docs/reports/issue-48-final-acceptance/report.md)。
- 验收仍为 **PARTIAL**：其中一个项目的 PROJECT_STATUS 当前入口仍声称 PR 未合并，恢复结果将其归为历史差异而未报告为当前摘要过期。该框架诊断缺口待后续最小处理。Issue #48 保持 OPEN / `status:verifying`；产品验收未知不等同于框架失败。
- 两个消费项目的恢复命令均返回 `NEEDS_REVALIDATION`/exit 1；HEAD、refs、干净工作区及关键文件哈希前后未变，没有修改项目数据或执行硬件操作。
- Issue #75 的独立新会话试验未启动，需独立授权；本轮不开始新功能。

## 历史快照（PR #100 合并前的 MAEF 0.3.16 状态）

## 当前状态（2026-12-08：PR #98 已集成，Issue #95 候选关联验证完成）
<!-- maef:historical -->

- PR [#98](https://github.com/zwdjoin/maef/pull/98) 已以 Merge Commit 合入：PR head `5dcadcdfd65eff967dea69fdbaec7d720b39d645`，merge/main `2a91e0b2bcbcaec904f2f83bd87b2900dc1c954d`，双父提交且 PR head 为 main 祖先。PR 必需的 7 项 CI 均通过；合并后 MAEF Python CI、Docs CI 均通过。
- PR #98 的功能交付版本为 0.3.15；本次报告和状态归档 PR 按仓库每个文件变更 PR 的规则只将版本元数据递增到 0.3.16，不改变运行逻辑。pyproject、运行时版本和 Skill manifest 同步；`verify_skill_sync.py` PASS。没有创建 Tag 或 Release。PR #98 独立技术评审绑定最终 head 并无阻断；GitHub 正式 Review submissions 为空，未将 Agent 评审称为账户审批。普通 Merge Commit 在未绕过门禁的情况下成功。
- 使用合并后 MAEF 0.3.15 对 IMU Analyzer 只读复验：C4 implementation SHA `f5ce773b0f139c79f72585f9de3ebbd9568af402` 精确匹配 PR #45 的提交列表；仓库、base、实时 MERGED 状态、最终 head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`、merge/main `dd8483d0f2926d8de47dcf49c8ce3395a8c74648` 及 PR 主线集成关系得到验证。中间提交的 squash 内容关系仍是 `UNKNOWN_NEEDS_REVIEW`，理由为缺少可证明的内容集成关系。
- Recovery 返回 `NEEDS_REVALIDATION` / exit 1，且识别 revision 87 checkpoint 与当前 HANDOVER 描述过期；此状态源自历史证据复核需求，不表示候选发现失败。C4 仍 `IN_PROGRESS`，正式验收 `UNKNOWN_NOT_INFERRED`，TBOX 未验证。复验前后 IMU HEAD/分支/refs/工作区及 Progress、HANDOVER SHA-256 均不变；未修改 IMU 仓库或执行硬件操作。
- Issue #95 已记录证据并关闭；#94 保持已关闭；#48 保持 OPEN / VERIFYING。最终报告见 `docs/reports/issue-95-integration/report.md`。剩余消费项目验收与 squash 中间提交内容关系仍未确认。

## 历史状态

下方仍保留此前阶段记录作为历史快照；恢复当前状态以本节、实时 PR/Actions 和 GitHub Issues 为准。
## 历史快照（2026-12-07：Framework Closure P1-A / P1-B 已集成）

- P1-B 代码合入点：main `805e2225cda0afa9a3976402ac15de1910cbbb84`（当时 MAEF 0.3.6）。本文档记录 PR #88 按版本门禁将元数据升级到 0.3.7，不改运行逻辑。P1-A 初始化幂等恢复通过 PR [#86](https://github.com/zwdjoin/maef/pull/86) Merge Commit 合入，merge `1aeacc73a935354a4d40bc6acb65350992f4f4fa`；P1-B Knowledge 与 SQLite 状态恢复通过 PR [#87](https://github.com/zwdjoin/maef/pull/87) Merge Commit 合入，merge `805e2225cda0afa9a3976402ac15de1910cbbb84`，Head `a75d4fec6c151eeb9f831ae90eeab5a00a6b7f9a`。
- P1-A 独立评审无阻断。P1-B 独立只读评审无阻断，绑定 PR #87 最终 Head；结论已保存为 [PR 技术评审记录](https://github.com/zwdjoin/maef/pull/87#issuecomment-7474401686)，该评论明确不是账户正式审批。
- P1-A 本地回归 305 项通过、40 个子测试通过；P1-B 最终本地全量测试 313 项通过、40 个子测试通过。PR #87 的 document-contract、base/contract Python 3.11、3.12、3.13 检查全部成功；PR #86 及两次合并后的主线 CI 也已成功。本文档状态 PR #88 为满足仓库版本门禁将版本元数据从 0.3.6 升至 0.3.7，不改变运行逻辑。
- Skill 同步、版本转换 0.3.5→0.3.6、Plugin/Skill 打包审计通过。P1-B 未修改 `storage.py`、SQLite schema、Task Engine、ADR 或公共接口；孤儿文件仅报告保留，发布状态只对精确匹配的已批准字节恢复。
- `.maef/progress.json` 仍为历史 revision 11，当前 `progress check` 为 INVALID、`recover` 为 NEEDS_REVALIDATION，原因是若干账本引用的历史 Git commit objects 不可用。本轮保留账本不改写，也未将其状态当成正式验收；本次真实合并与验证以 PR #86/#87、CI 和上述主线提交为准。
- 当前 P1 整改没有未完成项。历史阶段资料继续保留；后续 MAEF 工作回归实际项目问题驱动的维护。
## 历史快照（2026-12-06：Backlog #74/#58/#59/#71 统一验证报告初评有发现，修订后复评待完成）


- 验证代码基线：MAEF 0.3.1，PR候选版本按规则同步为0.3.2（元数据变更），GitHub main `3fbfdb5d886ff7e814f0c698c700e564f563e733`；源工作区保持干净。本轮所有持久化文档在临时验证分支 `codex/backlog-validation-202612`（`temporary clone path (host-local)`），基于该 main。
- 统一报告：`docs/reports/MAEF_BACKLOG_VALIDATION_2026-12.md`。使用 MAEF 0.3.1 progress 实现做七个隔离 #74 CLI 场景；初始独立评审发现原始输出未归档且第2场景配置错误，本轮补跑后七项符合预期（允许普通文档变更不失效，声明输入变化失效，缺输入/依赖不明 fail-closed）。
- IMU Analyzer 只读副本在 `<IMU_TEMP_CLONE>`，main `12d473bea9c6ac7598e4fae0e3ec3e4900304522`。获取账本所引用的精确历史 PR 对象后原账本 SHA 不变；progress check `VALID`，但任务执行 `INCOMPLETE`、正式验收 `NOT_ASSESSED`。recover 返回 `NEEDS_REVALIDATION`，存在23项任务 UNKNOWN、79项测试 stale、40项 UNKNOWN，且 next_action 和 HANDOVER 落后于 PR #36 已合并事实。未修改正式 IMU。
- #32–#34 已同批保存需求/实现追溯证据，但 REQ-025–027 状态直到 #35 才改为 IMPLEMENTED；REQ-024–027 当前均未 VERIFIED，REQ-028仍 APPROVED。PR #37开放。本轮未改变需求或验收状态。
- #58 授权规则可表达但撤销/过期/冲突/独立新会话缺实证；Issue 标签与最新评论状态不一致。#59 恢复入口仍陈旧；#71 的 #72 样本未产生状态专用提交，但 IMU M4 尚不足以证明整体重复劳动下降。四项均未由本轮关闭或改标签。
- MAEF `progress check` 仍因历史提交对象缺失为 INVALID；recover 对 MAEF 当前摘要为 NEEDS_REVALIDATION。原始数据和解释见报告；revision 11 未修改。
- 当前交付包括报告、隔离原始证据、恢复选择结果及0.3.2候选版本同步；非作者先后在初始提交与候选 `b0f15ee` 上评审：六项文档/证据问题已整改；b0复评发现恢复输出 SHA 过旧，已在 b0 重新运行并归档，最终新提交复评待完成。报告中的临时原始输出路径仅在当前主机有效，复核所需摘要、命令、SHA、退出码和计数已写入报告。
- 定向Skill/打包回归28 passed、7 subtests；0.3.2 wheel/CLI smoke通过；基于 origin/main→候选 0.3.2 的版本转换检查PASS。下一步：提交恢复输出及报告校正，推送本分支并复评最终 SHA；在仓库门禁允许时创建单PR并使用 Merge Commit。未触及 MAEF/IMU 权威账本、Issue或产品验收状态。

## 当前状态（2026-12-06：v0.3.0 最终交付实施中）

- PR #76、#77、#78、#79 已通过 Merge Commit 合入，当前 main 为 `0e9ebfd671b4dad0e2c8b73f1646040b73f16e33`，工作区干净。用户在 [Issue #73 comment 7451420533](https://github.com/zwdjoin/maef/issues/73#issuecomment-7451420533) 已批准精简ADR-STATE-003、新项目默认 schema v3、精确版本升级 0.2.7→0.3.0。本分支 `codex/feature/v03-final-delivery` 正在完成最终交付；未批准正式消费项目迁移、远端CAS或发布标签/Release。
- 最终验收复现：在新Git worktree中首次 `test-record` 因Git不保存空测试目录而失败。修复仅在两目录都缺失且Git索引无已跟踪测试记录时重建；若已跟踪数据缺失则仍拒绝。新增两个回归覆盖成功恢复和失败时不改文件树。
- 隔离实验使用IMU revision 60克隆，官方CLI迁移v1→v3后24任务、119测试和check/recover语义等价；精确回退恢复原始SHA。迁移中断可安全重试，损坏、缺失和后续更新均拒绝危险恢复。IMU正式仓库未写入。
- 临时项目由两个原生子Agent并行完成A/B，完成依赖A的C，并通过无聊天上下文新Agent恢复D；不同任务worktree合并干净，同任务revision冲突与Git合并冲突均可见。仅HANDOVER变更不使证据过期，相关输入变更会局部阻塞依赖任务，无关B/D仍可继续。此为本机/独立Agent进程验证，不是宿主重启或跨设备保证。
- 已验证基础：最终0.2.7提交的本地全量测试278 passed、41 subtests；PR #79与合并后CI、独立评审、wheel/Skill打包通过。现有性能、IMU revision 60隔离迁移及临时A/B/C/D实验详见 `quality/reports/v0.3.0-state-audit/validation.md`，无需重复运行未变化的实验。
- 本分支将默认新账本改为v3；显式v2及旧v1/v2读取不变，不自动迁移已有项目。ADR按用户批准范围更新为APPROVED。新版本0.3.0仅用于框架元数据/包版本，本轮不创建tag/Release，不改正式IMU账本；跨设备严格互斥和远端CAS仍不支持。

## 当前状态（2026-12-05：Issue #60/#64 已提交PR，当前head重新验收中）

- 实现分支 `codex/feature/60-64-current-state-ledger` 基于 main `35e2940bb276bcc53edfc6f0c6927bd53bc4d021`；核心实现提交为 `43ffa07049d2ceb657991ceae68dc9c158bf53eb`。单一PR为 [#69](https://github.com/zwdjoin/maef/pull/69)，目标main。初始head `15485ef42dec76357346c698685068bb5c6e5559` 的7项必需CI成功，独立只读评审无阻断，评审范围和结论已记入PR评论；随后将本次CI、包构建证据和交接更新纳入新提交，故合并必须重新核对最新head的CI及文档增量评审。
- 版本由0.2.1升至0.2.2，Skill同步清单检查、插件包构建、wheel构建及相关测试均已通过；完整命令/数据见 `quality/reports/issue-60-64/validation.md`。
- 功能边界：新账本只保存当前快照；v1兼容读取，迁移必须显式执行并备份，可在状态未变化且备份摘要匹配时精确回退。历史旧测试只有被当前有效PASS替代时才不再阻断。没有迁移正式MAEF账本或消费项目账本。
- 当前状态：实现和验证证据已推送，PR开放；还未合并或关闭Issue。#60/#64仍处理中，不将本地测试等同于交付验收。
- 下一步：提交当前交接/验证增量并推送，针对最终PR head复核七项必需CI及非作者评审，无未解决阻断后按授权使用Merge Commit。随后核验PR head进入main并关闭Issue。

## 当前状态（2026-12-05：Issue #60/#64 当前状态账本与证据恢复修复）

- 当前基线为 GitHub `main` `35e2940bb276bcc53edfc6f0c6927bd53bc4d021`；本地功能分支 `codex/feature/60-64-current-state-ledger` 从该基线创建。Issue #60、#64 均已按用户最新批次授权转为 `status:in-progress`。
- 授权允许本批采用 v2 单一当前状态快照、旧 v1 可读和显式迁移/安全回退；不自动迁移消费项目。#64 的旧测试可保留为历史证据，但只有被新当前 PASS 覆盖且不再是任务当前必需项时才标记 `SUPERSEDED`；未替代的失败/过期证据继续阻塞。
- 当前实现修改集中于 `src/maef/progress.py`、`src/maef/cli.py`、`tests/test_progress.py`、`docs/contracts/PROJECT_PROGRESS.md`、Skill进度指南及版本同步文件；MAEF 版本候选为 0.2.2。真实账本只在隔离副本上测试迁移和回退，仓库 `.maef/progress.json` 未改。
- 基线复现：v1 对每次 revision 深拷贝完整快照；80 次同快照记录达到 137,200 bytes。#64 隔离重现为 `NEEDS_REVALIDATION`、`stale_tasks=[]`、`stale_tests=["TEST-1"]`，尽管 `TEST-2` PASS 且匹配当前实现。
- 真实 MAEF revision 11 基线文件 79,739 bytes、SHA-256 `3ee8eecc…f2de322`；隔离迁移保留 8 条缺少本地 Git 对象的无效问题，check/recover关键字段相同，rollback恢复精确原件。首次基线检查见 `quality/reports/issue-60/validation.md`，本轮补充见 `quality/reports/issue-60-64/validation.md`。
- 最新本地验证：`test_progress.py` 61项通过（33.212秒）；`test_skill_sync.py` 16项通过（最终manifest上1.766秒）；Skill同步PASS/0；MAEF editable安装为0.2.2，CLI输出`maef 0.2.2`，环境检查PASS/0；`git diff --check`通过。完整命令与合成性能记录见`quality/reports/issue-60-64/validation.md`。尚未创建提交/PR，版本转换校验、独立评审和CI待PR head执行；满足最终质量门禁后才合并/关闭Issue。

## 当前状态（2026-12-05：Issue #66 验证中 Issue 状态）

- 最新主线基线：`38fa116bfa7619fd1deda0520ed3e244781aa6cc`；功能分支 `codex/feature/66-verifying-issue-state`，从该主线创建。Issue #66 已获授权并标记 `status:in-progress`。
- 本批在现有 MAEF Skill 中增加 `status:verifying` 及恢复时主动推进可执行验证、具体阻塞/解除和剩余范围待授权的状态规则。版本按 #65 规则从 0.2.0 升为 0.2.1；不新增运行时代码模块或治理服务。
- 已在 GitHub 建立 `status:verifying` 标签；结合真实验收依赖，#58 为 verifying、#59 保留 blocked（等待两个消费项目授权/PR及独立新会话证据）、#60 为 proposed；其他分类标签保留。每个开放 Issue 仅一个 status 标签。
- 实际命令、专项测试、耗时及 CI/评审统计见 `quality/reports/issue-66-efficiency/validation.md`。本地只运行受影响的 Skill 同步/版本验证；完整强制回归交由现有 CI。
- PR、最终评审与 CI 结果以 GitHub 实时状态为准。Issue #66 在 Merge Commit 集成及验收记录完成后关闭；不新建记录型 PR，不修改消费项目。

## 当前状态（2026-12-05：Issue #65 MAEF 0.2.0 与 PR 补丁递增）

- 接手基线：`main` / `origin/main` 为 `e751651a04d605f6e12414f5458009298c85892e`，工作区初始干净；功能分支 `codex/feature/65-version-0.2.0`。Issue #65 已由用户授权并标记 `status:in-progress`。
- 当前改动将 `pyproject.toml`、运行时 `maef.__version__` 与 Skill 同步清单升级到 0.2.0；更新版本管理说明及 Skill；现有 `verify_skill_sync.py` 检查运行时/项目元数据一致，并能按 PR base/head SHA 检查有文件变化的 PR 恰好递增一个 patch。此次明确授权的 0.1.0→0.2.0 是校验器中的一次性初始基线例外；其他 MAJOR/MINOR 升级仍需单独授权。
- GitHub CI 在原 `base` 工作内增加 PR 版本转换检查，保留原七项必需检查和 main 集成检查；不改变仓库保护、Tag 或发布。`verify_environment.py` 比较包元数据与运行时版本；历史完整性输出分别显示 0.1.0 历史基线与当前包元数据版本。
- 已通过：Skill 同步/递增定向测试 15 项；Skill 打包测试 4 项；全量 `pytest tests` 为 243 passed、37 subtests passed；历史原件边界检查；历史参考回归；原生示例 15 项；`verify_environment.py`；CLI 输出 `maef 0.2.0`；wheel 在源码目录外安装验证；Skill 插件包及 wheel 资源版本校验。PR 七项 CI、独立评审和集成状态以对应 GitHub PR 实时记录为准。
- 代码及验证证据已提交，并由唯一交付 PR [#67](https://github.com/zwdjoin/maef/pull/67) 评审。head `42e83e7` 的七项必需 CI 全部通过，非作者独立技术评审无阻断；最新合并状态以 PR 页面为准。工作证据入口：`quality/reports/issue-65-versioning/validation.md`。不发 Tag、不发布软件包。Issue 只有在 PR 集成且验收证据齐全后关闭。

## 当前状态（2026-12-05：第一、二批已合入；#60只读恢复摘要实施中）

- 最新 main：PR #62 Merge Commit `0657ca77dec973e3c08b3a55f796fdde02eda157`，两个父提交；PR head `ff781f55ea9201edaad816ff06945a85bb1f1457` 已验证为 main 祖先。PR #61/#62 各七项必需检查通过。PR #62 独立评审无阻断。
- 第一批 #57/#54/#56 已随 PR #61 合入并关闭。第二批规则已随 PR #62 合入，但 #58/#59 仍 OPEN + `status:blocked`：#58 缺授权撤销/过期/冲突及独立新会话验证；#59 缺两个真实消费项目功能 PR 和新会话验证。消费项目未改。
- 当前 #60 分支：`codex/feature/60-progress-summary`，基于上述 main；实现提交 `b41e04aacd0c7a1c2dc5b44ec4b5d389d35230ef`、`e7a1a7f23d1488999ec5afdade21ec04c800c077`。仅新增可选 `maef progress recover --summary`，供 Agent 首轮读取恢复摘要；完整恢复检查、状态和退出码保持一致，默认完整输出不变。不改进度账本 Schema、历史记录、业务需求或任务状态。
- 实际账本 baseline：79,739 bytes、revision 11；账本哈希在测量前后不变。恢复摘要输出由 51,205 bytes 降至 20,804 bytes（59.4%），状态与关键恢复字段一致。`progress check` 实际为 INVALID/1，`recover` 为 NEEDS_REVALIDATION/1；原因是 3 个历史提交对象在非浅克隆对象库中缺失，保留 8 条引用错误，ready_to_resume=false、正式验收未知。详见 `quality/reports/issue-60/validation.md`。
- #60 的 Schema/迁移/历史重写并未获授权，本轮仅做基线、只读摘要和方案评估。若未来确需改存储格式，须先单独获得决定；当前建议先维持 v1、观察真实使用，不能据本次小样本推导长期增长。

## 当前状态（2026-12-05：第二批阶段授权与需求追溯）

- 最新 main 是首批 PR #61 的 Merge Commit `65e58ef6a7220240e0430978fdf6f9cf7c3a6417`，原 PR head `c94fb70eb27d37e0ccdf7f8e6cb6d2ffd81e8f22` 已验证为其祖先；主线 CI 成功。
- 第二批分支 `codex/feature/58-59-requirement-delivery` 已从该 main 创建；#58/#59 状态为 `in-progress`。用户一条批次授权覆盖第一、二批；无需重复请示。#60 只授权基线、上下文读取优化和最小方案评估；schema/迁移/历史写回仍排除。
- #58/#59 本批只完善通用 MAEF Skill 与需求约定：显式阶段授权的边界继承、需求批准/实现/集成/验收分别呈现、需求驱动功能与需求记录同一 PR 回写。已有 CLI、状态机和数据 Schema 不变；消费项目正式数据未修改。
- MAEF 历史账本只读结论：新克隆直接检查 revision 11 为 `INVALID`；显式 fetch PR #22 原 head 后 `progress check` 为 `VALID`。`progress recover` 仍 `NEEDS_REVALIDATION`（历史证据陈旧并保留一项真实失败），正式验收未知；不因进度规则变化而写回账本。
- #59 的真实消费项目双 PR/新会话应用验收尚未验证；本批使用隔离合成验证，不能将其报告为真实消费项目已验收。细节见 `quality/reports/issue-58-59/validation.md`。完成本批后继续已授权 #60 的只读基线及无 Schema 变更优化；若需要 schema/迁移/历史改写，停在具体决策请求。

## 历史快照（2026-12-05：首批 Git 历史、分支和 Issue 状态管理，PR #61 合并前）

- 当前主线为 PR #55 的 Merge Commit `c5180555d1fd233576dd921f258b9a132f379036`，本地与 `origin/main` 同步。PR #55 已关闭 Issue #49；PR body 含合并后 CI 与实际效率数据，未另建记录型 PR。
- 首批分支 `codex/feature/57-54-56-git-issue-workflow` 整合 #57、#54、#56：为 MAEF 自身仓库规定 Merge Commit 并保留消费项目独立策略；补充类型化短分支命名；采用互斥 GitHub `status:*` Issue 标签。#54/#56/#57 已标记 `in-progress`，#58/#59 标记 `ready`，#60 仍是 `proposed`，第三批开始时仅按用户批准的子范围转为处理中。
- GitHub 已允许 Merge Commit；本批不更改仓库设置。验收须在 PR 后检查双父合并提交、PR 原始 head 为 main 祖先；Issue 标签要在真实 review/close 流程中检查互斥、保留分类标签及关闭状态。
- 本地 Skill 同步、文档及实际 Issue 状态验证待执行。详细范围与命令入口见 `quality/reports/issue-54-56-57/validation.md`；本批必须用 Merge Commit 集成后再进入 #58/#59。

## 历史快照（2026-12-05：Issue #49 提交、评审与 CI 效率改进，PR #55 合并前）

- Issue #46 与 #48 均已由 PR #51—#53 的已合入成果关闭；本轮不重复实施。PR #53 已合入 main，当前主线为 `6b4f7ce833e6b0544328530b6c6883592bd2f333`。
- revision 11 账本未修改。当前克隆非浅克隆；其本地对象库含 `6cb4144`、`b95ce19`，缺少主线外的 `865e79a`、`928af9e`、`ccd649d`。按远端已核实 SHA 在隔离仓库精确获取后，将对象作为临时 alternate 提供给隔离主线副本：`progress check` 为 `VALID`、退出码0；`progress recover` 仍为 `NEEDS_REVALIDATION`、退出码1，原因是多项历史证据提交相对当前 main 已过期，且保留的 `TEST-MAEF-PHASE1-CONSUMER-NEUTRALITY` 原始结果为 `FAIL`。这不是账本格式错误，也不证明产品验收；正式账本与历史 SHA 保持不变。
- Issue #49 的效率基线取自 PR #51—#53：3个PR、4次独立评审、18次工作流运行、63项必需检查、约65分钟证据跨度、无额外用户介入；Token 使用量未知。PR #51—#53 的 PR 检查记录可见 push 与 pull_request 对同一提交重复触发；main 当前仍要求原七项检查。
- 本分支仅调整两份 GitHub Actions 工作流的触发与并发取消策略，并补充 Skill 的低风险自检、按变更影响复评、有效证据复用及避免紧密轮询规则；不改分支保护或七项检查，不修改 `.maef/progress.json`，不涉及 IMU。
- 验证与提交状态见 `quality/reports/issue-49-efficiency/validation.md`；PR、最新 CI、独立评审及 Issue 关闭情况须按实时 GitHub 状态更新。

## 历史快照（2026-12-05：Issue #46/#48 修复与恢复检查，PR #53 合并前）

- PR #51 已合入 `main`（2026-12-05 squash；merge SHA `f6cd840daf8bffe5ee5ac6ab3139c657c740e262`），完成 #46 过期 VERIFYING 任务安全恢复，并首次补充 #48 实时 PR/主线/验收状态分离。PR #52 已合入 `main`（2026-12-05 squash；merge SHA `ae4cd0f5afe4db94ce282c9a4ba5da1926621917`），补充评审前记录准确 PR 编号和真实 squash 场景验证。#46 已关闭；#48 因合并后发现 HANDOVER 重复当前标题造成恢复不确定而重新打开。
- 两批的最终 head 均通过仓库7项必需检查，独立复核无阻断。合并后主线 MAEF Python CI 与 Docs CI均成功。当前完整维护测试为237 passed、38 subtests；Skill同步检查及11项同步测试通过；历史资产完整性检查通过。
- IMU Analyzer 只在隔离副本进行只读复核，正式项目未修改。历史revision 12 ledger仍因缺失历史Git对象标记INVALID；`M1-SIGNAL-CORE`仍为VERIFYING；正式业务验收保持UNKNOWN。MAEF工具不会改写这些项目记录或推导验收。
- MAEF `.maef/progress.json` revision 11 为 `INVALID`，引用的历史提交对象当前不可得；工具整体返回 `NEEDS_REVALIDATION`，账本内的下一步是旧快照，不当作当前任务授权或验收状态。以本文件当前摘要、实时PR与证据分别恢复，不重建或伪造账本。
- 当前恢复缺口：PR #52 已合入后的实际 `progress recover --remote --pr 52` 发现 `HANDOVER.md` 有两个被识别为当前的标题，返回 `CURRENT_RECORD_UNKNOWN`。已保留旧状态段并重命名为历史快照，整理唯一当前入口。该记录校正分支 `codex/p0-issue-48-recovery-checkpoint` 基于 `ae4cd0f5afe4db94ce282c9a4ba5da1926621917`；PR #53 待评审与合并。
- 本轮目标是完成 #48 恢复入口的真实验证，不扩大框架功能。PR #53 门禁通过并合入后，重新运行只读恢复，确认 HANDOVER 选中唯一最新摘要、PR/主线状态准确且产品验收仍未知；随后关闭 #48。无需仅为记录合并再创建PR。
- 详细的复现、修复、命令、退出码和边界见 `quality/reports/p0-issue-46-48/validation.md`。

## 历史快照（2026-12-05：Issue #48 squash 合并摘要修复，PR #52 合并前）

PR #51 已于 2026-12-05 合入 main（head `36a3347fee5bc09e29a2d09d30404b9833578726`，merge `f6cd840daf8bffe5ee5ac6ab3139c657c740e262`），Issue #46 已关闭。PR #51 合并后针对 main 执行实时恢复，发现当交接/状态文件由同一个 PR 更新、且以 squash 合并时，最新文件提交就是 merge commit；旧判断没有将其中仍写“等待本 PR 评审/合并”的内容标为过期。Issue #48 已重新打开，未把该缺口计为已验收；后续在本PR前置记录真实PR编号后，恢复工具可按编号精确匹配，不把其他PR的等待状态误归属。

后续修复分支 `codex/p0-issue-48-squash-checkpoint` 基于上述最新 main。当前下一步：等待本PR #52评审与合并，门禁通过后按授权集成。已增加真实 Git squash 合并回归，针对性相关测试3项通过；本轮完整回归236项及38个子用例通过，Skill同步11项通过；最终PR及独立初评已完成并有6项整改点；最终head复评待完成。本轮不新增核心判断；通过Skill规则要求在进入评审前记录具体PR编号，并用实际squash历史测试已有编号匹配逻辑。只报告集成状态，不推断产品验收。细节见 `quality/reports/p0-issue-46-48/validation.md` 的“合并后发现与修复”章节。

## 2026-12-05 P0 缺陷修复：Issue #46 / #48（实施与隔离验证完成，评审/集成待完成）

本批基于 main `5abd39e04d87739d3448189e8b72b8b802c9d4be`，在 `codex/p0-issue-46-48-recovery-reconciliation` 同一分支处理过期 `VERIFYING` 安全恢复及 PR 合并状态与当前交接摘要对账。恢复会递增 fencing token 并先进入 `BLOCKED`；之后须按 revision 显式回到 `READY` 并由新执行者领取。过期摘要可由实时 GitHub PR 与 mainline merge SHA 识别；不从合并、测试或账本状态推导正式产品验收，也不要求为单纯记录合并另开 PR。

隔离验证：完整 pytest `235 passed, 38 subtests passed`；Skill 同步检查通过、Skill同步套件11项通过。IMU 历史快照与远端最新 main 均只读检查，原正式仓库未改；其历史 revision 12 ledger 因缺失历史 Git 对象仍 INVALID，`M1-SIGNAL-CORE`仍VERIFYING，验收未知。MAEF 自身恢复探针同样保留既有 ledger INVALID，同时确认过期摘要及 PR #45/#47/#50 主线集成状态。详细命令、退出码、限制见 `quality/reports/p0-issue-46-48/validation.md`。

本地实现与联合验证已完成，正在等待独立评审；随后推送单一 PR 关联 #46/#48，并按 MAEF 既有合并授权核实最终 head、CI、评审和分支保护。Issue 只在对应验收实际满足后关闭。

# MAEF 项目状态

## 2026-12-05 会话内主动 PR 评审规则（实施中）

沿用已批准的 REQ-DL-01 局部范围，在现有 MAEF Skill 中补入授权 PR 的主动评审触发、同一 head 结论复用、跨会话接管和阻断整改复评规则；没有新增框架模块。PR #45 是真实验证对象。Skill同步检查、11项Skill同步测试及全量维护测试229项/38 subtests通过；固定实现提交的Plugin/Skill打包通过。head `bcfa4f12f66a2681bcb23ef4a3b7486d564748c6` 上已主动触发独立评审，七项CI通过；新 Agent 上下文复用同head结论且未重复派审。当前状态记录提交会改变head，最新评审/CI以PR #45实时状态为准。详细记录见 `quality/reports/requirement-management-20261205/pr-review-trigger.md`。REQ-001 和整个 REQ-DL-01 均未升级为已验收。



## 2026-12-05 独立宿主工程与验收依据恢复

独立 Codex Desktop 的恢复报告由 PR #43 合入（merge `a433dda9496067cd63dcf75837076c95d7167c1d`），其合并后 Python CI 与文档检查均成功。独立 ChatGPT 普通会话的 GitHub 连接器恢复报告由 PR #44 保存；其固定实验基线为当时 main `acacf2a116080f38267d52a9ff43f9bb2ad44878`。两份记录在 `quality/reports/requirement-management-20261205/independent-recovery.md` 分别保留，#44 对齐主线时保留了 #43 的 Codex 证据，未将两种宿主结果混记。实际 PR 检查、评审及合并状态见 [#43](https://github.com/zwdjoin/maef/pull/43) 和 [#44](https://github.com/zwdjoin/maef/pull/44)。

本次只核验工程状态与验收依据恢复；没有重跑宿主实验或产品测试，也没有证明 Skill 自动加载、其他设备本地现场恢复、消费项目验收或 REQ-001 整体验收。REQ-001 整体仍为 `PROPOSED`。


## 2026-12-05 工程闭环与验收决策恢复（PR #43 集成前快照）

本轮仅通过GitHub连接器，以main `acacf2a116080f38267d52a9ff43f9bb2ad44878`（#42）为固定基线恢复；#42已合并，下方“待PR审查”为历史状态。FA-T06最小子范围的授权、实现、历史失败/修复、测试、技术评审记录和#39主线集成链可恢复；当前基线七项检查全部成功，未重复运行产品测试。REQ-001整体仍PROPOSED，没有整体验收收据。执行宿主为Codex Desktop，不能冒称完成独立ChatGPT宿主实验。

该段记录的是PR #43 合并前的状态快照；报告和证据现已随PR #43合入main（merge `a433dda9496067cd63dcf75837076c95d7167c1d`）。当前联合恢复状态见本文档顶部。详细读取清单、六层状态区分、历史分支差异、授权与未知、下一步见[既有恢复报告补充](../../quality/reports/requirement-management-20261205/independent-recovery.md#2026-12-05-当前-main-工程闭环与验收决策补充恢复)。四条历史分支仍有主线外提交，不判定不存在成果、不删除；其他设备未推送内容/worktree未知。下一步审查本PR，目标ChatGPT宿主及真实项目应用仍需真实执行证据；不自动启动未批准候选或扩大FA-T06授权。

## 2026-12-05 独立 Codex 会话恢复核验（PR #43 合并前快照）

以 GitHub main `8dd2c85e5e745728d472487e642fab3f27b654e2`（PR #41）为本轮基线，按最小恢复入口独立核对授权、实现、失败/修复、评审、集成和未完成项；未重跑产品测试。FA-T06最小子范围已经实现、验证并集成，历史“尚未修复/未启动/待CI”不再是当前状态；`9689fc6`仅为#39历史合并点。实时核实#41已合并，当前基线Python/Docs CI成功。

本次仅完成独立Codex工程状态与证据恢复，不能冒称独立ChatGPT宿主试验或需求验收。REQ-001整体保持PROPOSED；独立ChatGPT最新工程闭环核验、验收决策恢复、跨宿主/真实项目应用仍未证明。详情、命令/退出码、状态冲突及下一步见 `quality/reports/requirement-management-20261205/independent-recovery.md`。本记录当时在 `codex/independent-recovery-20261205` 通过PR保存；随后由PR #43集成。此为阶段记录，当前状态见本文档顶部。


## 2026-12-05 FA-T06 Worktree 恢复闭环（当时的新会话核验前检查点）

PR #39 复用用户批准的 FA-T06 并已合入 main。原失败在基线复现；最小修改仅规范化测试路径比较，覆盖 clean/dirty 链接 worktree、分支/HEAD/路径/ahead=1 和恢复前后状态不变。最终实现提交 `026a25fdd9dd87813ddb458640915c6c4ff956bb` 的定向、进度和全量测试均通过；独立Reviewer复核实现及最终PR head `605613e91e22c3f7ebda489f2f4c7cc2fd3040fc`，无阻断。PR七项检查和合并后主线 Python/Docs CI全部成功。PR合并提交及当前main均为 `9689fc60bc71778252fecabd9a401ef37e66ae43`。本次未改运行时代码、Skill、Schema、消费项目或产品数据。命令、失败和修复输出见 `quality/reports/requirement-management-20261205/fa-t06-closure.md`、`final-validation.txt`；GitHub检查快照见 `github-integration.json`。独立ChatGPT后续核验记录见PR #44及本文件顶部；REQ-001整体仍PROPOSED。

PR #40 的首次CI发现状态文档中包含消费项目专名，通用性回归检查因此失败；保持测试门禁不变后修正文案，修订提交的PR检查及合并后主线Python CI、文档检查均通过。失败摘录、本地229项/38 subtests通过结果及集成检查快照见 `quality/reports/requirement-management-20261205/`。

## 2026-12-05 PR #37 已集成：研发成果持续记录规则

PR #37 head `33876cc1f269b646d74c4a048fbf76d451fe1863` 已合入 main，merge commit 为 `5331f8101f3a7b09a28dc6e58432e8f177110b9f`，父提交为本次基线 `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 与 PR head。PR head 的 7 项必需 CI 全通过；合并后 main 的 `MAEF Python CI` 和 `MAEF Docs` 也以成功结束。

通用Skill现要求：每项有实际研发成果后写回项目现有权威记录；ChatGPT维护产品意图/需求/决策来源，Codex主Agent单点维护工程状态并汇总，子Agent返回可核验成果；失败、阻塞、冲突和中断均记录，必要记录未保存或未回读时不得声称受影响交付完整。Skill同步、打包及进度文件已有失败/并发/中断恢复场景验证记录见 `quality/reports/requirement-management-20261204/continuous-recording-validation.md`。没有新增代码、数据库、状态机或调度器。

REQ-001整体仍为 `PROPOSED`。独立会话实验只验证产品规划上下文恢复；工程执行恢复、验收决策恢复、消费项目验收和完整Codex消费闭环未验证。FA-T06 Worktree测试失败已定位为测试路径字面值与规范化路径不一致的可能原因，但缺陷未修复、候选任务未启动。

## 2026-12-04 REQ-001 子范围复核及持续记录机制实施

用户报告的独立 ChatGPT 新会话以 main `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 为基线，成功恢复产品规划上下文；本轮将其作为用户报告的子范围证据，未声称完整工程或验收恢复，REQ-001 仍为 `PROPOSED`。证据见 `quality/reports/requirement-management-20261204/new-session-product-context-recovery.md`。

Worktree 定向测试在该基线实测退出码1、`StopIteration`。隔离复现确认恢复结果有链接worktree及 ahead 1；当前原因是测试字符串比较未处理 macOS `/var` 到 `/private/var` 的规范化。尚未修复，运行时代码未改。原始输出、复现和最小修复验收见 REVIEW、既有 FA-T06 及对应 `quality/reports/.../worktree-main-9a206b5*` 文件；FA-T06 未启动。

PR #37 原始文档记录提出了研发成果持续持久化要求。本轮在同一PR分支把该要求落实到现有 MAEF Skill：单一权威记录、主Agent汇总、子Agent返回证据、失败/阻塞/中断留记录、保存失败不得宣称完整交付；未新增数据库或状态引擎。本地Skill同步11项、打包4项、进度冲突/原子写入失败/失败测试留存/跨进程恢复5项均通过。Skill/Plugin包从实现提交 `86960483024ca96e362058acc793f20a7ce24e3f` 构建且ZIP检查通过；独立评审无阻断。远端CI仍须绑定最终PR head核对。详见 `quality/reports/requirement-management-20261204/continuous-recording-validation.md`。REQ-001整体和消费项目验收均不因此晋级。

## 2026-12-04 通用需求记录与状态对账（实现及主线集成完成，实际应用待验证）

基于 PR #32 的 REQ-001 草案，在独立分支实现项目自有 Markdown 需求注册表的只读编号/状态/证据检查，并扩展 `progress check` 输出：账本状态有效性、任务完成状态、产品验收状态分开呈现。REQ-001 整体仍为 PROPOSED，仅通用状态管理与MAEF自身需求维护子范围获用户授权。消费项目需求留在各自仓库；未新增数据库或默认模板内容。MAEF状态对账见 `docs/requirements/README.md`，只将原有变更标为有来源、正式需求映射及验收未知，不从旧任务DONE推导需求VERIFIED。

本地 Python 3.11 隔离验证：定向需求校验、状态转换/重复ID/状态映射和 progress validity-vs-completion 用例通过；全量 pytest 228 passed、38 subtests、1 failed。唯一失败`test_worktree_ahead_of_remote_is_reported_without_switching`在干净基线与本分支均以`StopIteration`失败，原始输出见`quality/reports/requirement-management-20261204/`；未改探测逻辑、未跳过测试或降低门禁。排除该已证实基线失败后MAEF/进度套件64 passed、10 subtests。历史完整性、Skill同步、源码外wheel及CLI通过。

PR #33 最终 head `2ad70a53d841fc32aed33d9cf4493727994fd3af` 通过所有必需 CI 及独立只读技术复核，并以 merge commit `8fcb34fb72188f9d6ddb229f477a28c48f46ac6b` 集成到 main；PR #32 原始提交是该集成提交祖先，其有效需求和产品知识已进入 main，GitHub 状态为 MERGED。主线合并后 base 3.11/3.12/3.13、contracts 3.11/3.12/3.13 和 document-contract 检查全部成功。REQ-001 仍为 PROPOSED；仅通用需求状态管理及 MAEF 自身状态维护子范围实施并集成。真实 ChatGPT 新会话恢复、Codex 消费需求闭环及消费项目实际应用验收仍未验证。未修改消费项目。

进度拆分：通用功能实现完成；main 集成完成；真实 ChatGPT 新会话恢复、Codex 消费需求、消费项目需求表试用和项目级验收尚未验证。下一阶段进入真实应用验证，不扩展需求管理功能。

真实应用验证已开始：对一个现有项目自有需求文档执行只读 CLI 检查，因该文档不使用 MAEF 注册表要求的`## REQ-...`标题而返回`INVALID`/进程退出码1；没有自动转换或写入项目文件，项目 HEAD、工作区和目标文件摘要前后不变。该探针同时发现 INVALID 结果此前虽在 JSON 中为1，CLI进程却退出0；已在后续独立PR修复并添加回归测试。修复后对真实文档的结构性 INVALID 返回码与 JSON 一致。该结果是格式兼容探针，不是需求验收；实际项目适配仍需由项目维护者按本项目规则决定是否建立注册表入口。

修复已通过 PR #35 合入；PR head `becbddbbbd884f48223a1501e4fa7bc532324608`，main merge commit `c2cab3e4204ad5e25d0c6def29f124921958f0f2`。需求校验专项 3 项通过，MAEF/进度相关回归 64 passed、1 项已证实的 Worktree 基线失败；Skill同步工具与11项同步测试通过。PR必需CI及该主线提交的七项CI均通过。以上不改变真实产品文档格式不兼容的结论，也不构成项目需求验收。

## 当前目标

维护独立通用的多 Agent 研发协作 Skill 和少量确定性工程工具。只根据实际问题改进框架，不将消费项目特定事项作为 MAEF 的强制前置或发布条件。

## 当前基线

- 源码与版本状态以当前仓库 Git 分支、提交及工作区为准；包版本号不唯一标识源码。
- 本轮框架与消费项目解耦已实现并完成本地验证；工作分支与交付状态见 `HANDOVER.md`。
- MAEF 的功能验证不等于任何消费项目的兼容性验收、产品验收或正式发布。

## 2026-12-02：项目自主协作与恢复改进

本轮已完善现有 MAEF Skill 与项目任务/进度/交接模板：按项目现状选择最小协作能力，只从项目权威任务源挑选已授权且依赖满足的任务，并在当前会话允许范围内持续推进。没有新增调度器、数据库或消费项目配置，也不承诺后台持续运行。任务状态及修订见 `.maef/progress.json`；当前 worktree、提交和验证以最新 `HANDOVER.md` 为准。

只读消费项目核对显示：具体项目可能要求通用Skill/进度记录之外的正式调度、租约、独立工作区、评审和验收凭据。MAEF不替代这些项目规则；未满足时不应启动受影响任务。案例证据留在隔离验证报告，不进入默认模板或产品代码。

## 入口

- 通用协作与恢复：[MAEF 原生协作 Skill](../../skills/maef-native-development/SKILL.md)
- 项目边界：[CONTEXT.md](../../CONTEXT.md)、[架构说明](../../docs/architecture/ARCHITECTURE.md)
- 进度与恢复接口：[PROJECT_PROGRESS 契约](../../docs/contracts/PROJECT_PROGRESS.md)
- 部署与升级：[PROJECT_DEPLOYMENT 契约](../../docs/contracts/PROJECT_DEPLOYMENT.md)
- 可选消费项目案例：[examples/consumers/README.md](../../examples/consumers/README.md)

PR #40 文案修正时的本地验证：MAEF 项目文档检查和维护测试229项/38 subtests通过；首次CI失败与修订后CI及主线CI的最终结果分别见 `pr40-consumer-neutrality-ci-failure.txt` 和 `pr40-github-integration.json`。
