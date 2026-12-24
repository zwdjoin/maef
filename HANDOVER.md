## 当前恢复入口（2026-12-25：MAEF #143/#144/#147/#148 批次）
<!-- maef:current -->

- 授权为 #140 v1.0 + #143/#144/#147/#148；不扩大至其他 Issue、消费项目、发布、数据库迁移或仓库保护配置。Skill 宿主激活 UNKNOWN，规则已读取，不声称激活。
- #143：PR #150 Merge Commit/main `5f731020d14cf7536dffa06be968e7346d6999fb`，head `30c180f2d96260dfe00d66be37cac06c730c025b` 为第二父且祖先关系通过；PR 和 main CI、独立 Review PASS。残余 TOCTOU 已文档化。
- #144：PR #151 head `18516d129793611d8e1ba3dabb3e7d5b262b608f` 以 Merge Commit `4378efa6184eb451225a81ccdc1b4afc7fd7cca6` 合入，head 为第二父和 main 祖先。七项 PR 检查和 main run 528 均成功，独立 Review PASS。Python 3.12 本地全套 512 passed、168 subtests；Issue #144 已关闭。
- #147 PR [#152](https://github.com/zwdjoin/maef/pull/152) 已于 2026-12-24 以 Merge Commit 合入。PR head `640e58414bc8d0508f6b8c0f67fc8322368a5baf` 是 merge `dd231d518376c660083571bca0f4bc0c74d33ab6` 第二父且为 main 祖先；main push Python CI 和 Docs CI 均 SUCCESS。实现/验证 head `0af24c2d35f6c23750e7095351fd294f4f205730` 的本地 pytest 518 passed、201 subtests；Skill sync/environment/history/version/wheel/diff 检查通过。独立技术 Review 最终无剩余发现；正式 GitHub Review submissions 为空。Issue #147 已关闭并移除 in-progress 标签。版本 0.5.11。
- #148 PR [#153](https://github.com/zwdjoin/maef/pull/153)，worktree `/workspace/maef-issue148`，branch `feature/issue-148-independent-reviewer`；实现 Head `d6acb56d555d543d44ecac6aaa8fd27f2dede577`，base `dd231d518376c660083571bca0f4bc0c74d33ab6`，version 0.5.12。契约区分 Developer/Reviewer execution，same instance = FAIL，无法核验 separation = INCOMPLETE 且不能满足 Review gate；对 base/head/scope/contract changes 使旧结论 STALE，保存历史；技术结论与 GitHub Review/正式审批分开。当前 exact Head pytest 525 passed、222 subtests；targeted 7 passed、21 subtests。Skill sync、version transition 0.5.11→0.5.12、environment verifier、wheel payload/hash audit、diff check PASS；wheel SHA-256 `8ae23591a012237d49baab8f25e0eb9cc046f0b4c0a47ffc4ecf65442375149a`。PR #153 七项 CI 均 SUCCESS；独立复评在此 head 后待确认。Issue #148 acceptance #10 对 PR #142 的只读端到端审查：head `d661ae28da2ed0807a1e990d693e2d5d10802dcd` / base `85ab288c1509ae0eb78c38b2039b054ad28a8846` 技术 PASS；Reviewer task `/root/review_issue143` 与 Developer task `/root` 分离，host session ID UNKNOWN。PR #142 六个 Python jobs + Docs 成功；作者/current GitHub login 同为 `zwdjoin`，现有 Review `6495347566` 为 author COMMENTED，不是 APPROVE；正式非作者审批 PENDING，branch protection review API 403，规则 UNKNOWN。PR #142 保持 Draft/OPEN、基于旧 main；没有修改或尝试审批它。

## 历史恢复快照

## 当前恢复入口（2026-12-08：PR #100 已合入；Issue #48 部分验收）
<!-- maef:historical -->

- MAEF main `0a55933d22194e496468733562597d73db305f84`，版本 0.3.17；PR #100 Head `9927771f28fde8cb01828c2ae35a5af09350c223` 经 Merge Commit `0a55933d22194e496468733562597d73db305f84` 集成，双父与 head 祖先验证通过。合并后 Python CI run `47975104581`、Docs CI run `47975104609` 均成功。
- PR #100 技术独立评审绑定最终 Head 并 PASS；GitHub 正式 Review submissions 为空，不能混称账户审批。正常 Merge Commit 被 GitHub 接受，无绕过参数；保护设置 API 对当前身份不可读（403）。
- Issue #48：OPEN / `status:verifying`。真实消费项目探针验证了 HANDOVER 当前过期摘要、checkpoint stale/unknown 诊断和任务/验收边界；仍有一个框架缺口：一个项目的 PROJECT_STATUS 当前入口中，已合并 PR 仍写作 OPEN，但 recover 只将其列为历史差异，未列为当前摘要过期。具体项目信息仅在验收报告中记录；不修改消费项目文件，不关闭 #48。
- 恢复探针前后两个消费项目的 HEAD、refs、工作区及指定状态文件哈希均未变化；产品任务、正式验收和未知状态没有被改写。两条 recover 命令 exit 1 / `NEEDS_REVALIDATION`，不等于本次测试失败。
- 本批验收及可复核哈希见 [`docs/reports/issue-48-final-acceptance/report.md`](docs/reports/issue-48-final-acceptance/report.md)。MAEF `.maef/progress.json` revision 11 历史账本保持不改。
- 下一步只确认 PROJECT_STATUS 当前入口诊断的最小修复范围；Issue #75 独立新会话试验未启动，需另行授权。先核对最新 main、worktree 和 GitHub 状态，不重复已完成复验。

## 历史快照（PR #100 集成前）

## 当前状态（2026-12-08：PR #98 已集成，Issue #95 候选关联验证完成）
<!-- maef:historical -->

- PR [#98](https://github.com/zwdjoin/maef/pull/98) 以 Merge Commit 合入：PR head `5dcadcdfd65eff967dea69fdbaec7d720b39d645`，merge/main `2a91e0b2bcbcaec904f2f83bd87b2900dc1c954d`；双父提交、原始 PR head 主线祖先检查通过。PR 7 项必需 CI 和合并后 Python CI、Docs CI 均通过。功能交付版本为 0.3.15；本次文档归档按仓库版本规则仅递增元数据到 0.3.16，不改变运行逻辑。无 Tag/Release。
- 独立 Agent 技术评审对最终 head 无阻断；GitHub 正式 Review submissions 为空，二者未混称。PR 在不绕过门禁的情况下以 Merge Commit 成功。
- 使用合并后 MAEF 0.3.15 只读复验 IMU PR #45：发现 C4 的精确提交成员关系、候选关联、PR MERGED、最终 head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`、merge/main `dd8483d0f2926d8de47dcf49c8ce3395a8c74648` 和 PR 主线集成。squash 中间提交内容关系保持 `UNKNOWN_NEEDS_REVIEW`。恢复返回 `NEEDS_REVALIDATION` / exit 1，指出 HANDOVER 当前摘要和 revision 87 checkpoint 过期；C4 仍 `IN_PROGRESS`，正式验收 `UNKNOWN_NOT_INFERRED`。
- 只读性通过：IMU HEAD `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`、main、refs、干净工作区及 Progress/HANDOVER SHA-256（分别 `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`、`41cbc5342c82af890028ad5965bb641d4b3d027992748bf3bd43d96b1ca6530e`）运行前后不变。未修改 IMU 文件或执行 TBOX 操作。
- Issue #95 已记录集成及复验结果并关闭；#48 仍 OPEN / VERIFYING。完整记录：`docs/reports/issue-95-integration/report.md`。不启动其他 Issue；后续由消费项目维护者完成 TBOX 验收和记录修订。

## 历史状态

下方仍保留此前阶段记录作为历史快照；恢复当前状态以本节、实时 PR/Actions 和 GitHub Issues 为准。
## 历史交接快照（2026-12-07：Framework Closure P1-A / P1-B 已完成）

- 恢复入口：从从 P1-B 合并后的 `main` `805e2225cda0afa9a3976402ac15de1910cbbb84`（当时 MAEF 0.3.6）恢复；当前状态记录 PR #88 按版本门禁将版本元数据升级为 0.3.7，不改运行逻辑。P1-A 由 PR #86 合入，merge `1aeacc73a935354a4d40bc6acb65350992f4f4fa`；P1-B 由 PR #87 合入，merge `805e2225cda0afa9a3976402ac15de1910cbbb84`，PR Head `a75d4fec6c151eeb9f831ae90eeab5a00a6b7f9a`。
- P1-A 修复项目初始化目标预检、配置最后原子创建及失败后安全重试。P1-B 识别并保留无法安全重建的 Knowledge 孤儿文件；只在目标字节与有效批准内容完全一致时恢复 PUBLISHED 与事件。冲突和已发布内容缺失/变化仅报告，不覆盖。没有数据库 schema、Task Engine、ADR 或公共 API 变更。
- 最终验证：P1-B 全量测试 313 passed、40 subtests；Skill 同步和代码修复版本 0.3.5→0.3.6 门禁通过；本记录 PR 再将元数据升至 0.3.7；Plugin/Skill 构建及审计通过。PR #87 的文档检查、基础矩阵和 contracts 矩阵在 Python 3.11/3.12/3.13 均成功；合并后的 main Python CI 与文档 CI成功。独立评审无阻断，GitHub 记录见 https://github.com/zwdjoin/maef/pull/87#issuecomment-7474401686。
- 进度账本：`.maef/progress.json` revision 11 的 `progress check` 当前 INVALID，`recover` 为 NEEDS_REVALIDATION，原因是若干历史提交对象缺失。账本未修改，避免在无法验证历史引用时重写；它不代表本次 PR 未完成。项目状态与集成证据以 PROJECT_STATUS、PR #86/#87 及主线 CI 为准。
- 本批两项缺陷均已完成，不需要恢复任何未合入实现。后续若开展 MAEF 工作，先以实时 main、PR 和具体产品问题为准；不重复运行已通过的 P1 测试，除非代码再次变化。
## 历史交接快照（2026-12-06：P0 规则按需加载）

- 恢复入口：从 MAEF 最新 `main` 检查分支 `codex/p0-skill-loading`，本机 worktree `/Users/zwd/.codex/worktrees/maef/p0-skill-loading`；本批起点 `16c30ba06eaa52a9b589fbda7a1ae3bbfcc7c125`，版本从 `0.3.2` 调至候选 `0.3.3`。
- 范围：压缩 Skill 入口、按任务路由、建立规则来源索引、移除重复描述，明确普通 Bug 修复最小读取/命令/质量门槛；调整 Coordinator/Knowledge/Reviewer 角色提示。没有修改 Core 运行逻辑、宿主配置、用户级 Skill、插件缓存或消费项目。
- 关键文件：`skills/maef-native-development/SKILL.md`、其 `references/` 规则入口、`.agents/` 角色说明、`AGENTS.md`、版本与同步元数据、`tests/test_skill_sync.py`。验证报告：`quality/reports/p0-rule-loading/validation.md`。
- 已执行结果：同步清单 PASS；Skill 同步单测 25/25；Skill/Plugin 打包测试 4/4；Issue #74 已有回归单测 1/1；CLI 源码入口显示 0.3.3；链接检查和 `git diff --check` PASS。没有运行无关的全量产品套件；最终 head 的 PR 必需 CI 仍须完整通过。
- Codex 扫描显示两个旧副本：用户级 `0.3.0`、插件缓存 `0.2.3`，均为过期副本；当前宿主加载选择 UNKNOWN。本批没有安装/清理/禁用副本，不能以源仓库更新代替 Desktop/CLI 实际加载验证。
- 接手时先看该分支的实时 GitHub PR/CI/评审和当前 head。若未完成，继续此分支，先完成独立复核，再完成版本转换检查、推送及 PR 门禁；满足质量门禁后按 MAEF `Merge Commit` 规则集成。若 GitHub 已显示合并，先验证 main 中的原始 PR head，不重做已完成工作，也不为单纯状态补记另开 PR。

## 历史交接快照（2026-12-06：MAEF Backlog #74/#58/#59/#71 统一验证）


- 工作目录：本机临时克隆（具体路径不作为持久入口）；分支 `codex/backlog-validation-202612`；起点 MAEF main `3fbfdb5d886ff7e814f0c698c700e564f563e733`、基线版本0.3.1；为满足含文件变更PR的补丁版本规则，本分支候选版本同步至0.3.2（无运行时行为改变）。这是因原工作区 `.git` 只读而建立的临时共享克隆；原 MAEF 工作区保持干净 main。
- 初始审查基线：`a8d507302800689b035e33b24efce3ef3d316901`，已推送到该分支并由独立评审者检查；初评发现需修订项。当前正在同一分支按评审结果补充证据和修正恢复入口；以 Git 实时分支状态确认最新 SHA、推送及 PR。
- 主要交付：`docs/reports/MAEF_BACKLOG_VALIDATION_2026-12.md`。其中包含四项 Issue 对账、七个 #74 隔离 CLI 场景、IMU M4 PR/CI/需求追溯、真实 recovery 结果及效率统计。
- IMU 使用只读临时副本，GitHub main `12d473bea9c6ac7598e4fae0e3ec3e4900304522`；账本 SHA `10c72ab280c4ece2af50c77f454e7ca38c13d8761b1b488a13c2e0adfe8da9d0` 未变。为验证历史提交可用性，仅在临时 clone 获取账本引用的 PR refs。
- 初评审查SHA `a8d507302800689b035e33b24efce3ef3d316901`发现原始场景输出未持久归档、scenario2配置误写、旧恢复标记冲突、#58状态口径和#74关闭结论过强等问题，已修订。候选 `b0f15ee69b1c8933b8874f0ebf6f5468763991f8`复评又发现恢复输出的current_head落后一提交；已在b0上重跑并保存，选择的Handover为本批最新段。最终新提交复评待做。
- 结果摘要：#74 七场景按纠正后的配置重跑并归档，全部符合预期；#58撤销/过期/冲突与独立会话仍缺验证且Issue标签/评论不一致；#59 需求证据随#32–34同批，状态在#35才更新，当前M4正式验收未完成且交接陈旧；#71 #72单样本避免状态专用提交，但真实M4批次仍有明显记录/CI成本，不能严格因果比较。Issue均未改动。
- 恢复证据：IMU `progress check` VALID，不等于执行完成；任务状态 INCOMPLETE、验收 NOT_ASSESSED。`progress recover --remote --pr 32 --pr 33 --pr 34 --summary` exit 1 / NEEDS_REVALIDATION，ready false。MAEF自身 check exit 1 / INVALID（缺少历史对象），recover exit 1 / NEEDS_REVALIDATION。详见统一报告。
- `tests/test_progress.py` 在 MAEF 基线 SHA `3fbfdb5...` 实际运行：85 passed、14 subtests passed；版本/Skill定向回归28 passed、7 subtests passed；0.3.2 wheel摘要、安装环境及 CLI smoke 通过。未重跑IMU产品测试或全量MAEF测试；未改运行时代码。
- 独立初评已完成；候选b0复评发现的问题已修复，最终新head复评尚未完成；不要报告四项Issue均验收或已关闭。此次只更新文档/验证证据，不改产品代码；不修改Issue。
- 本轮没有更改 MAEF `.maef/progress.json` 或 IMU `.maef/progress.json`，没有改变需求批准/正式验收。GitHub自动审查拒绝了更新 #58 Issue 正文/标签的请求，理由为历史指令限制 Issue 写入；未使用替代接口绕过，四个Issue维持原状态。

## 最新检查点（2026-12-06：v0.3.0 最终交付实施）

- PR #79 已以 Merge Commit `0e9ebfd671b4dad0e2c8b73f1646040b73f16e33` 合入 `main`，原PR head已核实为第二父提交。最新用户批准见 Issue #73 comment 7451420533：精简ADR-STATE-003、新项目默认schema v3、一次性升级0.2.7→0.3.0；不迁移正式消费项目、不做远端CAS、不打标签/发布。
- 本轮唯一代码修复：v3首条测试记录若在新worktree遇到两侧测试目录均为空缺，且Git索引没有已跟踪测试记录，可安全重建空目录；部分缺失或已跟踪数据缺失仍fail closed。实现、两项回归、契约及Skill同步均在本分支。
- 真实隔离账本迁移/精确回退和中断重试均通过；24任务、119测试及恢复分类没有变化。数据备份SHA、异常负例、原始recover对账、真实子Agent A/B/C/D任务、同任务竞争和100任务性能表见 `quality/reports/v0.3.0-state-audit/validation.md`。临时项目A/B/C/D最终check VALID，execution COMPLETE，但acceptance仍NOT_ASSESSED。
- 前一PR的最终验证及实际修复保存在 `quality/reports/v0.3.0-state-audit/validation.md`。定向109 passed/14 subtests、全量278 passed/41 subtests及0.2.7 wheel/Skill打包已有证据；本批仅重跑受影响的默认格式、ADR范围和版本转换测试及必要回归。
- 当前分支 `codex/feature/v03-final-delivery` 从main `0e9ebfd...`创建。恢复时先读Issue #73指定用户批准，核对本分支改动与最新CI/评审。新增默认行为不会迁移已有v1/v2账本；跨设备严格互斥、远端CAS、消费项目正式迁移及产品验收依然范围外。无版本tag或Release授权。

## 当前交接（2026-12-05：Issue #60/#64 PR已建立，最终head待复核）

- 基线：main `35e2940bb276bcc53edfc6f0c6927bd53bc4d021`；开发分支 `codex/feature/60-64-current-state-ledger`；实现提交 `43ffa07049d2ceb657991ceae68dc9c158bf53eb`。请先检查实时GitHub与工作区，不能按旧交接假设PR/CI状态。
- 已提交的实现涵盖schema v2单快照、v1兼容与显式备份迁移/受保护回退，以及旧测试证据替代判定。版本0.2.2；本地定向测试、Skill同步、环境、wheel和Skill包构建已验证。核心证据在 `quality/reports/issue-60-64/validation.md`。
- 当前实际状态：[PR #69](https://github.com/zwdjoin/maef/pull/69) 已创建。初始head `15485ef42dec76357346c698685068bb5c6e5559` 的七项必需CI成功，独立只读评审无阻断；其结论已在PR评论中注明评审者、范围及精确head。评审不等同于GitHub账户批准。本状态/验证补充将形成更新head，必须重新确认检查和文档增量评审。
- 继续步骤：提交并推送本次状态与证据更新，在最新head核验七项检查、独立评审和阻断意见；满足门禁后使用Merge Commit，确认双父、PR head进入main，再关闭两个Issue。合并结果在GitHub PR/Issue记录为实时权威，不再创建单纯记录合并结果的PR。
- 不要自动迁移 `.maef/progress.json` 或消费项目账本；真实MAEF ledger仍保留8项缺失Git对象问题，迁移不改变INVALID结果。性能样本主要显示存储减少，写入时间差异小且受噪声影响。Token使用量未知。

## 当前交接（2026-12-05：Issue #60/#64 当前账本及证据恢复）

- 恢复基线：`main` / `origin/main` 实际最新提交 `35e2940bb276bcc53edfc6f0c6927bd53bc4d021`；功能分支 `codex/feature/60-64-current-state-ledger`。最新 GitHub Issue #60/#64 用户评论已授权一个批次实现 v2 单一当前快照、v1兼容/显式迁移与回退、旧测试证据替代判定；消费项目不自动迁移。
- 已完成代码：`src/maef/progress.py` 支持v1/v2读写、显式`progress migrate --to 2`与状态未变化时精确`progress rollback`，并安全绑定原v1备份摘要；`src/maef/cli.py`摘要保留`evidence_status`、`required_by`与`superseded_by`。未替代的失败或过期当前证据继续阻塞。
- 真实账本隔离迁移/回退等价验证通过：原件SHA `3ee8eecc…f2de322`恢复一致，原有缺对象问题仍保留；正式工作树 `.maef/progress.json` 未迁移。v1/v2合成80 revision文件分别约137,200/1,525 bytes，运行时间差异小且不据此宣称提速。
- 已完成最终本地验证：进度专项61项通过（33.212秒），Skill同步16项通过（1.766秒），manifest默认检查PASS，editable安装/CLI/environment核对通过；实际性能、复现和迁移等价证据见`quality/reports/issue-60-64/validation.md`。工作区修改尚未提交。
- 下一步：复核完整diff，使用中文提交说明提交同一分支；以提交SHA运行`verify_skill_sync.py --check-version-transition --base-ref 35e2940... --head-ref <commit>`确认0.2.1→0.2.2只增一次patch；构建Skill包并推送创建单一PR。随后进行独立评审及最终head七项CI；符合门禁后Merge Commit合并，核对双父和head祖先，再按Issue验收关闭#60/#64。不可依赖旧分支或合并摘要推断。
- 限制：当前历史MAEF账本检查仍因8个历史Git对象缺失为INVALID，正式项目验收未知；迁移仅证明格式/当前状态等价，不补齐Git历史或提升状态。用户Token不可由现有工具读取时记录未知。

## 当前交接（2026-12-05：Issue #66）

- 当前分支 `codex/feature/66-verifying-issue-state`，基线 `38fa116bfa7619fd1deda0520ed3e244781aa6cc`，MAEF 版本由 0.2.0 升至 0.2.1。
- 已按 Issue #66 授权扩展 Skill 状态规则并在 GitHub 建立 `status:verifying`；#58 为 verifying，#59 因真实消费项目 PR/新会话验收依赖且缺相应项目授权而 blocked，#60 为 proposed，#66 按 PR 阶段推进。GitHub Issue 为实际状态权威；继续时先读取实时标签和评论。
- 专项测试、版本转换命令、效率实验计时基准、失败/重试与评审/CI开销入口：`quality/reports/issue-66-efficiency/validation.md`。不运行无关本地全量测试；七项强制状态由 CI 验证。
- 后续：完成 Skill 同步与定向测试，提交同一批次唯一 PR；最新 head 必须有非作者评审，原七项 CI 通过；按 Merge Commit 合入、核对双父和 PR head 可达性，关闭 #66。复用 PR 评论记录合并和效率结果，不追加版本 PR。

## 当前交接（2026-12-05：Issue #65 版本维护）

- 先读 `AGENTS.md`、`CONTEXT.md`、本文件和 `PROJECT_STATUS.md`。当前主线基线 `e751651a04d605f6e12414f5458009298c85892e`；本地分支 `codex/feature/65-version-0.2.0`。
- 用户授权 #65：首个版本升级 PR 使用 MAEF 0.2.0；未来每个有文件差异的 MAEF PR 在同一 PR 内 patch +1，一 PR 多次提交只加一次；主/次版本另行授权；不发布 Tag/软件包。唯一首升例外 `0.1.0→0.2.0` 由本任务校验逻辑明确限制。
- 实现及本地验证已提交：版本来源/运行时一致性检查、PR base/head 转换校验和 CI 步骤、Skill 规则、版本说明、历史核验输出校正。定向及全量测试、源码目录外 wheel 安装、22 个 Schema、插件/Skill 包元数据均通过。准确命令、退出码和修正过的无效调用见 `quality/reports/issue-65-versioning/validation.md`。
- 唯一交付 PR 为 [#67](https://github.com/zwdjoin/maef/pull/67)。评审检查点 `42e83e7` 的独立技术评审无阻断、原七项必需 CI 全部成功；仓库保护仅要求这七项状态。集成前务必重新读取 PR 实时 head/检查/评论；满足门禁后以 Merge Commit 合入、核对 PR head 可达并关闭 #65。不得创建 Tag、发布包或第二个版本 PR。GitHub PR 是合并状态权威，本文件及验证记录保留本次评审检查点。
- 若开启新会话，先核对远端 PR 和 main 实时状态；验证证据与精确 commit 绑定，合并后再更新本交接，不依赖本段旧快照推断完成状态。

## 当前状态（2026-12-05：MAEF 批次 1/2 集成及 #60 只读优化）

- 最新集成主线：`0657ca77dec973e3c08b3a55f796fdde02eda157`（PR #62 Merge Commit）。PR #62 head `ff781f55ea9201edaad816ff06945a85bb1f1457` 是 main 祖先；合并提交双父已核对。PR #61/#62 的七项必需检查均通过。
- #57/#54/#56 已随 PR #61 合入并关闭。PR #62 将 #58/#59 通用授权及需求追溯规则合入；两 Issue 因真实应用验收未完成仍开放并标记阻塞。不得在 MAEF 中伪称消费项目双 PR 或独立宿主验证已完成。
- 当前开发分支：`codex/feature/60-progress-summary`，基线为上述 main；实现提交 `b41e04aacd0c7a1c2dc5b44ec4b5d389d35230ef`、`e7a1a7f23d1488999ec5afdade21ec04c800c077`。当前工作只围绕 #60 已授权范围：真实账本读路径测量、`progress recover --summary`、Skill 使用说明、隔离 CLI 回归。PR #63 创建后以其实时 head/CI/评审作为远程状态来源；没有改写 `.maef/progress.json`、Schema 或消费项目账本。
- 真实账本 SHA-256 `3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322`，79,739 bytes，revision 11。测量前后字节/哈希/mtime 相同。当前 clone 非 shallow，但仍缺 `865e79a`、`928af9e`、`ccd649d` 对象；主线 `progress check` 为 INVALID/1，`recover` 为 NEEDS_REVALIDATION/1，保留 8 个对象引用错误，正式验收 UNKNOWN_NOT_INFERRED。详见 `quality/reports/issue-60/validation.md`。
- `--summary` 输出实测从 51,205 降至 20,804 bytes，关键恢复字段及 exit code 与完整输出一致。它仍执行完整恢复，因此只证明首轮上下文输出减少，不证明扫描耗时降低；准确 token 数未知。
- 下一步：将本分支两项提交推送并建立 PR #63；针对最终 head 完成一次独立只读评审并等待全部七项必需检查。符合门禁后显式使用 Merge Commit，验证双父与原始 PR head 祖先关系。合并后 #60 的长序列/存储迁移验收仍未完成；任何 Schema、迁移或历史改写须等用户决策。#58/#59 保持开放，消费项目的真实验证需等消费项目自身授权。

## 当前状态（2026-12-05：第二批 Issue #58/#59）

- 最新 main 基线：`65e58ef6a7220240e0430978fdf6f9cf7c3a6417`。首批 PR #61 使用 Merge Commit，原 head 可达；PR #61 七项 CI 和合并后主线 Python/Docs CI 成功，#57/#54/#56 已关闭。PR body 有新克隆和账本诊断结果。
- 当前分支：`codex/feature/58-59-requirement-delivery`，目录 `/Users/zwd/work/project/maef`；开始时基线与 `origin/main` 相同、工作区干净。已确认 PR #61 远端功能分支自动删除且无未集成提交；本地清理已集成短期分支。
- 当前授权：用户指令批量授权 #58/#59，issue comments 记录了来源和范围；#58/#59 为 `status:in-progress`，#60 仍 `status:proposed`。#60 获批的只是第三批基线/上下文读取优化/方案评估；任何 Schema、迁移、历史账本写回需独立决定。
- 本批修改 Skill 及 `docs/requirements/README.md` 的通用规则，不改 CLI/Schema/数据库、不写入消费项目。目标是授权范围继承、部分进展可见，以及需求驱动产品变更与需求记录同 PR。现有 check 只校验格式/字段存在，不据此声称需求通过。
- 首批完整验收：PR #22 原提交链的三个历史对象在新克隆初始缺失，按准确 PR head fetch 后 revision 11 `progress check` 由 INVALID/1 变 VALID/0；`progress recover` 仍 NEEDS_REVALIDATION/1，旧失败保留。当前 MAEF 正式账本未改。
- 下一步：对临时项目执行同 PR 需求/实现/测试回写探针；运行受影响的 RequirementTests、Skill sync 与文档检查；按独立 Reviewer 和七项 CI 完成一个 #58/#59 PR。真实消费项目两次产品 PR/新会话应用验收不在本仓库证明，保持未验证；后续如需项目写入先遵守消费项目授权。之后直接进入 #60 获批的只读/非 Schema 子范围。

## 历史快照（2026-12-05：首批 Issue #57/#54/#56，PR #61 合并前）

- 主线基线：`c5180555d1fd233576dd921f258b9a132f379036`，本地 `main` 与 `origin/main` 一致且干净。PR #55 Merge Commit 已合入；Issue #49 CLOSED，合并后 Python CI/Docs CI 均成功，PR body 保存最终证据。
- 当前分支：`codex/feature/57-54-56-git-issue-workflow`，基于上述 main，工作目录 `/Users/zwd/work/project/maef`。临时旧 worktree `/private/tmp/maef-takeover-sidecar-20261129` 指向不存在 gitdir，未动。
- 开放任务状态：首批 #57/#54/#56 为 `status:in-progress`；第二批 #58/#59 为 `status:ready`；第三批 #60 保持 `status:proposed`，开始时再明确只读/非 schema 变更的获批子范围。五种 `status:*` 标签按 #56 创建，既有分类标签保留。
- 本批已修改 MAEF 根仓库合并约定、通用 Skill 及状态/验证记录；明确 MAEF PR 使用 Merge Commit，消费项目规则不变；增加分支类型命名及 GitHub Issue 标签使用规则。Skill 同步检查通过，相关 11 项测试通过，docs 约定 9 项文件检查及 diff 检查通过；未重复运行无关产品测试。
- 下一步：独立复核最终提交，更新 #54/#56/#57 为 review，一个 PR 关联三项；按 Merge Commit 合入后在新克隆验证原始 PR head 的历史可达性、验证 issue 状态转移并关闭三项，再进入已授权 #58/#59。不得重写历史、迁移账本、改分支保护或修改消费项目正式数据。

## 历史快照（2026-12-05：Issue #49 效率改进，PR #55 合并前）

- 基线：分支 `codex/issue-49-ci-review-efficiency`，从 `main` `6b4f7ce833e6b0544328530b6c6883592bd2f333` 创建。PR #51—#53 已合入，Issue #46/#48 均关闭；本轮只处理 #49。
- 历史账本复核已完成且保持只读：在本地非浅克隆上，revision 11 的两个主线祖先对象可用，三个主线外提交对象本地缺失。用远端已确认的完整 SHA 在 `/private/tmp/maef-ledger-objects.OFfEIS` 精确获取，并在隔离副本 `/private/tmp/maef-ledger-check.nerFPt` 临时挂接对象后，`maef progress check` 返回 `VALID`/0；`progress recover` 返回 `NEEDS_REVALIDATION`/1，因历史测试证据相对当前 head 过期且原始消费者中立性测试记录为 FAIL。未改写账本、SHA 或证据；未执行远端全量历史查询及产品测试。
- #49 实施范围：避免 feature push 与 PR 对同一变更重复跑 CI；保留 main push 集成验证、pull_request 检查和七项必需状态；为新提交启用同一 PR 内旧工作流运行的取消；补充 Skill 的文档自检、普通代码针对性评审、Skill/依赖/核心变更验证深度、head 增量复评和证据/轮询节制规则。本地 YAML/触发/并发/检查矩阵断言通过，Skill 同步 11 项通过，文档必需文件检查及 diff 检查通过；Reviewer 对基线工作树首轮只读检查无阻断。提交后仍须绑定最终 SHA 复评，并等待 PR 的七项 CI 实际结果。
- 效率基线来自 PR #51—#53：3个PR、4次独立评审、18次工作流运行、63项必需检查、约65分钟证据跨度、0次额外用户介入；Token 未知。工作流与状态检查配置、实际命令及结果统一记录在 `quality/reports/issue-49-efficiency/validation.md`。
- 下一步：更新准确验证记录并提交；推送分支并创建单一 PR；在最终 head 上完成独立评审、等待七项 CI 通过，按既有授权合并并关闭 #49。不得改分支保护或 `.maef/progress.json`。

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

后续修复分支 `codex/p0-issue-48-squash-checkpoint` 基于上述最新 main。当前下一步：等待本PR #52评审与合并，门禁通过后按授权集成。已增加真实 Git squash 合并回归，针对性相关测试3项通过；本轮完整回归236项及38个子用例通过，Skill同步11项通过；最终PR及独立评审待完成。本轮不新增核心判断；通过Skill规则要求在进入评审前记录具体PR编号，并用实际squash历史测试已有编号匹配逻辑。只报告集成状态，不推断产品验收。细节见 `quality/reports/p0-issue-46-48/validation.md` 的“合并后发现与修复”章节。

## 历史快照（2026-12-05：Issue #46/#48 修复评审前检查点）

- 工作分支：`codex/p0-issue-46-48-recovery-reconciliation`，基线 `5abd39e04d87739d3448189e8b72b8b802c9d4be`；隔离克隆 `/private/tmp/maef-p0-46-48`。桌面 MAEF 工作区原分支/文件未修改。
- 已完成：过期 `VERIFYING` 任务的 fencing 安全恢复；进度恢复识别当前摘要过期、PR实时合并状态和当前main，并与正式验收状态分栏；Skill和契约说明更新。
- 验证：完整pytest 235 passed、38 subtests；Skill同步及其11项测试通过；IMU历史快照和最新main只读复验。IMU正式项目未修改。细节见 `quality/reports/p0-issue-46-48/validation.md`。
- 已知限制：IMU历史progress revision 12 因隔离快照缺失历史Git对象仍为INVALID；MAEF/IMU探针都保留正式验收UNKNOWN，不能据此宣称项目任务完成。首次全量pytest因临时环境缺PyYAML在收集阶段退出2，安装项目声明的contracts extras后完整测试通过。
- 当前下一步：等待本PR独立评审；修复阻断意见（若有），推送最终head并核对所有必需CI；满足门禁后自主合并。未合并前不关闭Issue。
- 效率基线：本环境未提供可核验的会话Token用量遥测；开始任务时没有可复核的单调计时起点，不能伪报总耗时。评审轮次、CI运行数和人工干预将在最终交付时按实际记录。

# MAEF 当前交接检查点

## 历史快照：会话内主动 PR 评审规则（PR #45）

在既有授权内修改现有 Skill，不增加外部服务或调度器。开发分支 `docs/automatic-review-trigger` 已对齐 main `f3ff834e53daf96231b74301c00a12806f81a180`，同步提交 `3ef42260151175dc443bbe2da462a7d973b14ae5`；新增主动触发、待评审 PR 接管、同 SHA 评审复用和整改后复评要求。同步摘要校验、11项同步测试及全量维护测试229项/38 subtests通过。真实 PR #45 head `bcfa4f12f66a2681bcb23ef4a3b7486d564748c6` 已无提醒触发独立 Reviewer；新 Agent 上下文从交接和实时PR复用同SHA结果，未重复派审；该head七项CI全通过。此后状态报告提交会改变head，最新Head的CI/评审必须重新核对；结果保存在PR评论/检查记录。下一位从 `management/tasks/DEVLOOP-001-实施与验收计划.md` 的 REQ-DL-01、`quality/reports/requirement-management-20261205/pr-review-trigger.md` 及 GitHub PR #45 恢复；不要把当前部分验证写成完整交付。



## 独立宿主恢复与验收依据（2026-12-05）

PR #43 的独立 Codex Desktop 工程/验收依据恢复记录已合入 main（merge `a433dda9496067cd63dcf75837076c95d7167c1d`）；合并后 Python CI 与文档检查成功。独立 ChatGPT 宿主报告由 PR #44 单独保存，实验固定基线为当时的 main `acacf2a116080f38267d52a9ff43f9bb2ad44878`；两份宿主证据保持各自身份、读取范围和限制，并集中在 `quality/reports/requirement-management-20261205/independent-recovery.md` 的不同章节。PR #44 对齐主线时没有覆盖 Codex 记录，具体提交、评审和 CI 以 [PR #43](https://github.com/zwdjoin/maef/pull/43) 与 [PR #44](https://github.com/zwdjoin/maef/pull/44) 的 GitHub 记录为准。

两份核验均只恢复工程状态/验收依据，不重跑产品测试、不验证其他设备未推送现场或 Skill 自动加载。REQ-001 整体继续 `PROPOSED`；真实消费项目应用及完整产品验收仍未完成。新会话先读本文件与 `PROJECT_STATUS.md`，再按需读取上述独立恢复报告和需求入口。


## 2026-12-05 工程闭环与验收决策恢复（PR #43 集成前快照）

本轮仅通过GitHub连接器，以main `acacf2a116080f38267d52a9ff43f9bb2ad44878`（#42）为固定基线恢复；#42已合并，下方“待PR审查”为历史状态。FA-T06最小子范围的授权、实现、历史失败/修复、测试、技术评审记录和#39主线集成链可恢复；当前基线七项检查全部成功，未重复运行产品测试。REQ-001整体仍PROPOSED，没有整体验收收据。执行宿主为Codex Desktop，不能冒称完成独立ChatGPT宿主实验。

该段记录的是PR #43 合并前的状态快照；报告和证据现已随PR #43合入main（merge `a433dda9496067cd63dcf75837076c95d7167c1d`）。当前联合恢复状态见本文档顶部。详细读取清单、六层状态区分、历史分支差异、授权与未知、下一步见[既有恢复报告补充](quality/reports/requirement-management-20261205/independent-recovery.md#2026-12-05-当前-main-工程闭环与验收决策补充恢复)。四条历史分支仍有主线外提交，不判定不存在成果、不删除；其他设备未推送内容/worktree未知。下一步审查本PR，目标ChatGPT宿主及真实项目应用仍需真实执行证据；不自动启动未批准候选或扩大FA-T06授权。

## 2026-12-05 独立 Codex 会话恢复核验（PR #43 合并前快照）

以 GitHub main `8dd2c85e5e745728d472487e642fab3f27b654e2`（PR #41）为本轮基线，按最小恢复入口独立核对授权、实现、失败/修复、评审、集成和未完成项；未重跑产品测试。FA-T06最小子范围已经实现、验证并集成，历史“尚未修复/未启动/待CI”不再是当前状态；`9689fc6`仅为#39历史合并点。实时核实#41已合并，当前基线Python/Docs CI成功。

本次仅完成独立Codex工程状态与证据恢复，不能冒称独立ChatGPT宿主试验或需求验收。REQ-001整体保持PROPOSED；独立ChatGPT最新工程闭环核验、验收决策恢复、跨宿主/真实项目应用仍未证明。详情、命令/退出码、状态冲突及下一步见 `quality/reports/requirement-management-20261205/independent-recovery.md`。本记录当时在 `codex/independent-recovery-20261205` 通过PR保存；随后由PR #43集成。此为阶段记录，当前状态见本文档顶部。


## 最新检查点：FA-T06 已合并，待独立新会话核验

PR #39 `docs/fa-t06-authorized` 已按精确 head `605613e91e22c3f7ebda489f2f4c7cc2fd3040fc` 合入 main；Squash merge commit/current main `9689fc60bc71778252fecabd9a401ef37e66ae43`。七项PR必需检查、合并后 `MAEF Python CI` 和 `MAEF Docs` 均成功；独立Reviewer复核最终实现/证据，无阻断。只修改Worktree测试和MAEF项目记录；运行时源码、Skill、Schema、消费项目及产品数据未变。最终实现SHA `026a25fdd9dd87813ddb458640915c6c4ff956bb` 的定向1项、进度模块41项/10 subtests、全量229项/38 subtests通过。原始失败、依赖缺失及修复输出在`quality/reports/requirement-management-20261205/`，GitHub集成快照为`github-integration.json`。本次FA-T06编码/验证/评审/集成闭环已记录；独立ChatGPT新会话尚未运行，后续可按下列恢复入口核验，不把此项或局部试点当作REQ-001整体验收。

PR #40 `codex/fa-t06-merge-checkpoint` head `043ce3ef74c8d4b738c838f2fe5ca351aafae0dd` 已合入 main，合并提交为 `037e53b61536b8f59e3cf0d77f2ac0658d1bf6f5`。首次 CI 因通用状态文档含消费项目专名而失败；保持测试门禁不变，仅修正文案。修订后的 PR 检查、合并后主线 Python CI 与文档检查均通过；失败摘录及本地全量229项/38 subtests通过的输出均归档在 `quality/reports/requirement-management-20261205/`。集成检查快照见 `pr40-github-integration.json`。

新会话恢复顺序：先读根 `AGENTS.md`、`CONTEXT.md`、`PROJECT_STATUS.md`、本文件；再读 `management/tasks/DEVLOOP-001-实施与验收计划.md` 的 FA-T06、`docs/requirements/README.md` 的 REQ-001、`quality/reports/requirement-management-20261205/fa-t06-closure.md`、`final-validation.txt` 和 `github-integration.json`。只核验已声明的授权、测试/失败证据、评审、PR合并和未完成项；不要求重新扫描全仓。REQ-001整体仍PROPOSED。

统一报告：`quality/reports/requirement-management-20261205/fa-t06-closure.md`；授权与验收：`management/tasks/DEVLOOP-001-实施与验收计划.md` 的 FA-T06。

## 最新检查点：FA-T06 最小范围已授权

用户已批准 Worktree 测试路径规范化最小修复及真实研发闭环验证；详细范围和验收见 `management/tasks/DEVLOOP-001-实施与验收计划.md` 末尾 FA-T06 授权。该记录更新下方未授权候选状态，仅限本子范围。基线 main `2f7f1a85bb845ce21ce0a7bcad5d38df11be8c42`，ChatGPT 在 `docs/fa-t06-authorized` 保存授权，尚未修改测试或运行代码。Codex 接管同批分支/PR，核对工作区与 Skill 加载后实施，按现有规则持续回写证据；无需再次请求本范围授权。REQ-001 整体仍 PROPOSED。

## 2026-12-05 当前：持续记录机制已集成；REQ-001 整体仍待验证

- 用户报告的独立 ChatGPT 新会话以 main `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 为基线，通过 GitHub 读取规则、愿景、架构、需求、状态、交接、PR、CI与证据并恢复产品规划上下文。报告摘要见 REQ-001 及 `quality/reports/requirement-management-20261204/new-session-product-context-recovery.md`；这是用户提供的实验结果，不是本会话对其宿主操作的独立复现。
- 仅产品知识恢复子范围通过；工程执行恢复、验收决策恢复、消费项目验收及 REQ-001 整体验收仍未验证，REQ-001 保持 `PROPOSED`。
- 本轮复跑 Worktree 测试退出码1 / `StopIteration`。隔离复现确认恢复结果包含链接 worktree、`feature/worktree` 与 ahead 1；失败原因是测试以 `/var/folders/...` 原始字符串匹配返回的 `/private/var/folders/...` 规范化路径。证据见 `docs/requirements/REVIEW.md` 及 `quality/reports/requirement-management-20261204/worktree-main-9a206b5*`。FA-T06 仍为候选，修复未启动；最小候选只改测试路径比较。
- PR #37 head `33876cc1f269b646d74c4a048fbf76d451fe1863` 已以 merge commit `5331f8101f3a7b09a28dc6e58432e8f177110b9f` 集成到 main。PR head 的7项必需检查全部成功；合并后 main 的 Python CI 与文档 CI 也全部成功。独立只读复审无阻断，main 保护要求7项检查、意见解决、所需账户批准数0、禁止强推；完整验证见 `quality/reports/requirement-management-20261204/continuous-recording-validation.md`。
- 持续记录子范围已在现有Skill实现并集成；REQ-001 整体仍为 `PROPOSED`，产品规划恢复以外的工程执行/验收决策恢复、Codex完整消费闭环和消费项目验收仍未验证。机制依赖各宿主使用更新后的Skill，不是自动写入守护进程。
- Worktree用例在 main `9a206b5` 的失败及路径规范化复现仍留档；最小候选修复属既有FA-T06，未启动。无需新需求或任务编号。
- 新会话先读 `AGENTS.md`、`CONTEXT.md`、本文件及 `PROJECT_STATUS.md`；再按需读 `docs/requirements/README.md`、`docs/requirements/REVIEW.md` 和既有 FA-T06。不得把产品规划上下文恢复扩写为工程或验收现场已恢复。

## 2026-12-04 当前：通用需求管理已集成，转入真实应用验证

- PR #33 最终 head `2ad70a53d841fc32aed33d9cf4493727994fd3af` 已合入 main，merge commit 为 `8fcb34fb72188f9d6ddb229f477a28c48f46ac6b`。PR #32 原始提交 `fb15621b8e1725e8794e5c22233b08b9795068af` 是 main 的祖先，GitHub 已将 #32 与 #33 均标记为 MERGED；两者共用同一 REQ-001 条目，没有第二套需求权威。
- 实现能力：只读 `maef requirement check --registry FILE`；`progress check` 分开展示记录有效性、任务完成和产品验收。通用规则及 MAEF 自身需求对账见`docs/requirements/README.md`，操作入口见`skills/maef-native-development/SKILL.md`。
- 用户明确授予 MAEF 项目普通研发 PR 的持续合并权限，边界已记录在根`AGENTS.md`：必须已获实施授权、范围不扩大、最新必需 CI 成功、独立评审无阻断、评论解决并满足仓库保护；不适用于消费项目或高风险/新架构/发布等决策。
- 测试：全量本地 pytest 228 passed、38 subtests、1 failed；唯一 Worktree 探测失败在干净基线和本分支均复现为`StopIteration`，未跳过或掩盖。该问题已挂接既有`management/tasks/DEVLOOP-001-实施与验收计划.md`的 FA-T06；原始输出在`quality/reports/requirement-management-20261204/`。PR 最新检查和合并后主线 CI 均通过。
- 阶段状态：需求管理功能实现完成，main 集成完成；REQ-001整体仍为PROPOSED；ChatGPT独立新会话恢复、Codex消费需求闭环及消费项目实际应用验收未完成。没有修改消费项目。
- 真实应用探针：只读调用 MAEF 校验器检查现有项目需求文档，因缺少 `## REQ-...` 标题返回 `INVALID`，项目文件摘要、HEAD及工作区前后不变；没有改写项目文档。探针发现需求 CLI 的无效结果进程码与 JSON 不一致，已在后续缺陷PR修复；真实文件探针的 INVALID 结果现在以进程码1退出。此为格式兼容性检查，不代表项目需求验收。消费项目如何维护注册表入口由该项目规则决定。
- CLI修复 PR #35 已合入：head `becbddbbbd884f48223a1501e4fa7bc532324608`，merge commit `c2cab3e4204ad5e25d0c6def29f124921958f0f2`；PR及合并后主线 CI 全通过。校验结果进程码为 VALID=0、INVALID=1、执行错误=2；Skill与同步摘要已更新。
- 下一步：若消费项目授权并认为有价值，由项目维护者决定是否提供符合 MAEF 通用规则的注册表入口，再验证创建/更新/恢复及跨会话读取；保留该项目任务、门禁和正式验收权威。MAEF侧暂不增加需求管理功能。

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

先检查当前分支、工作区及Worktree，再阅读本交接和`PROJECT_STATUS.md`。新ChatGPT会话先读取`AGENTS.md`、`CONTEXT.md`、`PROJECT_STATUS.md`、本文件，再读`docs/requirements/README.md`中的REQ-001及本批状态。通过关联提交核验实现和测试证据；仅在记录缺失、过期或冲突时扩展源码扫描。下一工作是一个实际项目中的小范围需求记录与跨会话恢复验证，消费项目授权和验收规则由该项目独立决定。

PR #40 修正文案已在本地完成隔离验证：`python -m unittest discover -s tests -p test_maef.py -v` 通过；`python -m pytest -q tests` 为229 passed、38 subtests passed；`git diff --check` 和根状态文档通用性扫描均通过。对应原始输出为 `quality/reports/requirement-management-20261205/pr40-local-neutrality.stdout` 与 `pr40-local-full.stdout`。
# MAEF V0.4 最终验收增量（2026-12-18）

- 真实恢复：远端 main `ab6d37d0c65e9a2d59e33f67d52361f43f073de5`；PR #120 已合并（merge 也是该 SHA），#118 仍 OPEN/DRAFT。PR #120 双亲及候选可达关系已核验；六个 Python 3.11/3.12/3.13 base/contracts 检查和 Docs CI 成功。
- 本轮发现并修正 G7 benchmark macOS RSS 单位 bug：macOS `ru_maxrss` bytes 转 KiB，新增两条单元回归；G7 usage/usage_codex/benchmark 定向共 78 passed。Ruff 对两改动脚本通过，排除现有 shebang/non-executable 的 EXE001。
- Repeat=3 原始基准：`docs/verification/evidence/v04-g7-final/benchmark-macos.json`，摘要 `fe0d227635bdfb99818b8a25dbd2baf7a767174184c8a20744b81718d5545274`。墙钟与 CPU 观测已在实施记录；`/proc/self/io` 缺失，物理 I/O UNKNOWN。
- 当前恢复分支：`docs/v04-final-acceptance`，起点 main SHA `ab6d37d...`。预计改动需 PATCH `0.3.29 → 0.3.30`、G7 benchmark、回归测试和最终验收/检查点记录。
- 已完成：精确 head 独立评审 PASS；PR #121 首轮 CI 在 base（Python 3.11/3.12）与 contracts（3.11）因根 HANDOVER 新增了消费项目专名而失败，其余 job 被并发取消。已移除该名称并本地复验 `tests/test_maef.py` 42 passed；修正后的 head 仍需重新跑 CI。G1/G2/G3/G4/G6 PARTIAL，G5 限 PR #120 集成门禁 PASS，G7 PARTIAL；Desktop 来源/正文/规则执行与 Windows/Linux symlink 继续 UNKNOWN。禁止发布 0.4.0、打 tag 或修改消费项目。
