# 独立 Codex 会话研发状态恢复核验（2026-12-05）

本次来源为用户明确要求，仅使用 GitHub 仓库规则、需求、状态、交接及关联证据恢复，并以独立分支/PR保存；不修改产品代码、不直接修改main、不批准需求或扩大实施授权。不依赖其他会话记忆。执行者为独立 Codex 会话，不能冒称独立 ChatGPT 产品会话或正式需求验收主体。

## 基线与读取

GitHub main：`8dd2c85e5e745728d472487e642fab3f27b654e2`（PR #41）。本地原目录仍在旧 feature/m1-deployment-handover，未修改；独立检出 `/private/tmp/maef-recovery-20261205`，分支 `codex/independent-recovery-20261205`。已按根四文件→README/management→FA-T06/REQ-001→closure/final-validation/GitHub快照恢复；补读愿景、架构、路线、仓库Skill及progress reference/契约。未扫描全部源码，未运行产品测试。新检出只能证明GitHub同步状态，不能发现其他设备未推送成果。

## 六项结论

1. 产品目标：独立通用的原生协作Skill及少量确定性工具，帮助持续交付可运行、可测试、可验证的软件。具备知识捕获/提案、任务状态与租约、进度恢复及追溯、需求只读检查、契约/范围校验、受控资料部署升级和文件交接。规则、CLI和宿主加载是不同事实；不承诺后台自主调度或替代项目验收。
2. 最近成果：PR #33/#35交付只读需求检查、状态分层及INVALID进程退出码修复；#37交付持续记录规则；#39在已批准FA-T06最小子范围内仅修测试路径规范化及clean/dirty临时Git夹具，并完成评审/集成。#40/#41保存后续主线检查点。FA-T06授权不覆盖运行时重构、其他候选、消费项目或REQ-001整体。
3. 历史测试：最终实现 `026a25fdd9dd87813ddb458640915c6c4ff956bb` 定向1、进度41及10 subtests、全量229及38 subtests均exit 0，命令和输出见同目录fa-t06-closure.md/final-validation.txt。基线路径别名StopIteration已修；缺yaml造成收集exit 2后安装声明依赖重验通过；首轮评审要求补DIRTY及链接分支回读后已补验；#40通用性检查失败后仅修文案、保留门禁重验通过。上述为历史证据核验，非本轮重跑。实时查询#41已MERGED，当前主线Python/Docs两run成功（47383781503/47383781577），原始响应见independent-github-*.json。
4. 需求：REQ-001整体保持PROPOSED。通用需求管理、持续记录及FA-T06最小研发闭环已有局部成果；本轮完成独立Codex会话的工程状态/授权/证据恢复核验。独立ChatGPT会话对此最新工程闭环的验证、验收决策恢复、跨宿主真实加载、多项目实际应用及需求整体验收仍未证明。旧正式需求映射/批准未知处继续未知；FA-T06其余范围和DEVLOOP候选不自动获批。
5. 下一步：先审查本PR和差异范围；如需完成原计划明确要求的ChatGPT新会话实验，由该宿主按同一入口核验并留真实证据。之后按现有权威需求和授权选择真实应用问题；不因历史候选列表启动框架扩建。没有足够证据自行指定下一项代码任务为READY。
6. 风险：状态/交接保留多段旧“当前/尚未修复/待CI”表述，需求表也残留worktree基线失败和Codex闭环待验证概括；本次以新增检查点限定纠正，不删除历史。9689fc6是#39历史合并点，当前基线为8dd2c85；版本0.1.0不唯一标识源码。历史能力矩阵不是最新完整能力权威；旧需求映射和验收缺失不能推断。原目录过旧、Squash提交不在普通clone对象中均可能引发重复开发。

## 本轮命令与限制

- `git status --short --branch`、`git remote -v`、`git worktree list`：exit 0，确认原目录干净且为旧分支。
- 原目录 `git fetch origin`：exit 255，沙盒不允许写原.git/FETCH_HEAD；未提权或更改原目录，改用GitHub独立clone（exit 0）。
- `git clone https://github.com/zwdjoin/maef.git /private/tmp/maef-recovery-20261205`、新检出status/rev-parse/log/branch：exit 0。
- 初次比较实现提交：exit 128（普通clone无Squash前对象）；随后`git fetch origin refs/pull/39/head:refs/remotes/origin/pr39-evidence` exit 0，再执行`git diff 026a25fdd9dd87813ddb458640915c6c4ff956bb 8dd2c85 -- tests/test_progress.py` exit 0、无差异，确认已测测试文件与主线一致。
- GitHub工具查询PR #41、当前main push workflows、open PR搜索均成功；查询时无OPEN PR。响应原样保存在independent-github-0/1/2.json。
- 本轮不重跑既有测试、不运行新宿主/多Agent探针；检查记录格式、证据存在、JSON解析和diff，结果见independent-checks.txt。

本记录完成仓库状态恢复核验，不是产品新增功能或REQ-001批准/整体验收。下一位先读根四文件本轮检查点及本报告，再按关联证据读取，不重复实施FA-T06。

## 2026-12-05 当前 main 工程闭环与验收决策补充恢复
<!-- maef:current -->

### 实验身份及边界
本轮由用户明确要求通过GitHub连接器恢复，仅读取本仓库，未读取其他会话或采用会话记忆。真实执行宿主为Codex Desktop；因此本轮可证明独立会话的仓库工程状态和验收依据恢复，不能证明独立ChatGPT产品宿主实验已经完成。未运行产品测试或progress CLI，未全量扫描源码。只读核验已有结果与实际运行测试严格分开。

固定基线 main `acacf2a116080f38267d52a9ff43f9bb2ad44878`（#42），写入前复查main未移动。分支 `docs/recovery-decision-evidence-20261205`，仅经连接器写入文档/证据，不操作本地仓库、其他worktree、main、产品代码或保护设置。远程同步由本PR提交证明；其他设备本地/未推送成果、worktree与脏树未知，不能说不存在。

### 实际读取清单
恢复顺序为README/AGENTS → PROJECT_STATUS/HANDOVER/CONTEXT → REQ-001、REVIEW、既有FA-T06 → closure/final-validation/GitHub快照及本报告。补读愿景、架构、仓库Skill及progress reference、PROJECT_PROGRESS契约、RECOVERY_TRACEABILITY_2026-12-02.md；历史失败原件为worktree-main-baseline.stdout、full-suite-missing-contracts.stdout、pr40-consumer-neutrality-ci-failure.txt。范围核对仅取PR #39文件清单及tests/test_progress.py两个明确提交的blob，不展开其他源码。愿景与架构位置分别为docs/vision/VISION.md、docs/architecture/ARCHITECTURE.md；需求与任务为docs/requirements/README.md、management/tasks/DEVLOOP-001-实施与验收计划.md。
GitHub实时读取main提交/分支、全部7条可见分支、开放PR列表（空）、最近15条关闭PR、#39/#42详情、#39 review/comment（均空）、#39最终head及当前main checks；六条历史分支逐一比较main。原始响应见[连接器证据](recovery-decision-github.json)。本清单是本次实际范围，不宣称全部历史已审计。

### 目标、能力及最近成果
产品目标仍是独立通用的原生协作Skill和少量确定性工具，帮助交付可运行、可测试、可验证的功能；项目需求/授权/正式验收归各项目。现有资料支持知识捕获与提案、任务状态/租约、进度与只读恢复、需求格式检查、契约/范围/受控资料部署等能力；不是对全部实现的全量审计，亦不证明可信审批、后台调度或任意宿主加载。
#33需求检查和状态分层、#35 INVALID进程码修复、#37持续记录规则已集成；#39只改Worktree测试和记录，#40/#41保存其主线结果，#42保存Codex独立恢复证据。最近15条PR响应确认这些PR已合并。FA-T06不要重复实现。

### 验收决策恢复
|层级|恢复结论及依据|
|---|---|
|需求批准|REQ-001整体PROPOSED，缺少整体验收/批准依据，不晋级APPROVED或VERIFIED。历史需求映射、原始批准身份的独立认证仍未知。|
|实施授权|FA-T06末尾明确登记用户“批准”，仅允许测试路径规范化、隔离夹具、必要回归及记录/集成；其余FA/DL候选不因此READY。此为仓库授权记录的恢复，不是本轮新增批准或外部身份认证。|
|实现完成|最终实现026a25fdd9dd87813ddb458640915c6c4ff956bb；PR #39 head 605613e91e22c3f7ebda489f2f4c7cc2fd3040fc。实现仅测试路径比较和clean/dirty验证。|
|测试通过|final-validation.txt绑定上述实现：定向1、进度41/10 subtests、全量229/38 subtests，退出码均0；本轮没有重跑。被测与当前main的tests/test_progress.py blob均6cc6740c913283ecc597b115b8efe186a9dbfeef，证明该文件一致，不能扩称全树一致。|
|技术评审|closure及PR正文记录Reviewer fa_t06_review对精确实现和最终head无阻断；GitHub账户review submissions及inline comments均空。作者/Agent记录不是正式账户审批，也无法仅由此独立认证Reviewer身份。|
|主线集成|实时#39 merged=true，merge 9689fc60bc71778252fecabd9a401ef37e66ae43；#42 merged=true，merge即本轮固定基线。当前main七项检查全部success，#39最终head所见检查也均success。|
|正式验收|FA-T06工程实现/测试/评审记录/集成链可恢复；未找到REQ-001整体由项目验收主体确认全部标准的收据。不能由DONE/CI/合并推导正式验收。独立ChatGPT宿主及真实项目端到端验收仍待完成。|

### 历史失败及风险对账
- 原Worktree失败是路径字符串比较触发StopIteration（exit 1）；最终修复不删测、不修改运行时。缺yaml造成收集exit 2，安装声明依赖后通过。首轮评审缺DIRTY验收，后补齐；组合脚本末尾语法exit 2与其逐命令测试exit 0分别记录。#40首次文档通用性CI失败后仅修文案，后续集成记录为成功。失败证据未覆盖。
- 根状态/交接最新段仍写#42“主线集成待PR审查”；实时已MERGED，应由本段更新。历史9689fc6、8dd2c85及5932470分别是阶段基线，不是当前main；旧“未修复/未启动/待CI”及需求表旧快照需结合日期读取，不删除原文。
- 六条历史分支：design/native-codex-skill-20261129、review/autonomous-development-loop相对main ahead=0；audit/pr7-merge-20261129、audit/skill-main-merge-20261129各ahead=1；review/hist-001-reuse-migration ahead=3；review/hist-002-asset-recovery ahead=4。后四条有独有提交，主要为历史审计/设计/证据；不能仅以非祖先关系判未实现，也不能自动清理或重复开发，整树/内容等价及历史验收需相关任务获授权后再定向对账。开放PR为空不代表没有未交付分支成果。
- 旧候选计划“不自动合并”与根AGENTS后续持续合并授权适用范围不同；本轮更窄授权只保存独立分支/PR，不执行合并、不启动候选代码任务。版本号0.1.0不唯一标识实现；已安装Skill、宿主发现和实际加载继续分开。

### 本轮结果、阻塞与下一步
仓库目标/能力、工程进展与验收决策分层恢复完成；正式需求验收并未因此完成。连接器读取成功、两份测试blob一致、当前main七项检查成功，报告保留原失败与未知。新增证据可解析性及文档回读在提交后核对；PR状态以实时PR为准。
独立ChatGPT产品宿主实验受当前实际宿主限制，不能在Codex中伪造完成；其执行应在目标宿主沿相同入口留真实证据，无须重复既有产品测试。真实项目跨宿主应用、需求整体批准和验收仍需要相应项目责任方及授权；未定位其他设备状态不阻塞本次仓库证据PR，但阻止宣称完整本地工程现场恢复。下一步先审查本PR，再在真实项目既有授权中选择实际问题；没有依据自动启动FA-T01～05、DL候选或运行时重构。


## 2026-12-05 独立 ChatGPT 宿主真实恢复核验（原始实验记录）

### 宿主和权限事实
- 实际交互界面是普通 ChatGPT 聊天，不是 Codex Desktop/CLI/Cloud 执行会话；本会话直接调用已连接的 GitHub 插件，未调用 Codex。此结论基于当前会话宿主和工具实际执行；未执行 MAEF Skill 自动发现/加载探针，不推断其他宿主支持情况。
- GitHub 插件 `get_repo(zwdjoin/maef)` 成功：公开仓库、默认 `main`、连接账号 `zwdjoin`、pull/push/admin 权限均为 true；`get_user_login` 返回 `zwdjoin`。远端分支创建由 GitHub 连接器执行并成功；不代表具有本机 Git worktree 权限。
- 恢复基线：远端 `main` 为 `acacf2a116080f38267d52a9ff43f9bb2ad44878`，系已集成 #42 后的状态。记录分支 `docs/chatgpt-host-recovery-20261205` 直接从此 SHA 建立。与此前独立 Codex 恢复实验严格区分。没有使用其他会话记忆或本地项目目录。

### 实际读取范围及恢复结论
- 最小恢复入口依次为 `AGENTS.md`、`CONTEXT.md`、`PROJECT_STATUS.md`、`HANDOVER.md`；按其指引补读 `docs/requirements/README.md` 的 REQ-001、`management/tasks/DEVLOOP-001-实施与验收计划.md` 的 FA-T06、`fa-t06-closure.md`、`final-validation.txt`、`github-integration.json` 和已有 `independent-recovery.md`；补读仓库 Skill、愿景及架构的直接入口。仅定向查 PR #39/#43、主线和 PR 检查；没有全量扫描源码。
- 产品目标：项目无关的原生多 Agent 协作 Skill 与少量确定性工程工具，用于支撑可运行、可测试、可验证的产品交付。项目自己的需求、架构、授权和正式验收不由 MAEF 自动取代。现有记录描述知识捕获/提案、任务/租约、进度恢复、需求只读检查、契约/范围校验与受控部署；并非本次对全部代码或宿主 Skill 加载的验证。
- 最近集成成果：PR #33 需求只读校验与状态分层；#35 INVALID 进程退出码；#37 持续记录规则；#39 在明确局部授权内修复 Worktree 测试路径别名并增加 clean/dirty 夹具；#40/#41 后续集成检查点；#42 独立 Codex 恢复记录。#43 在本次ChatGPT实验发生时仍 OPEN，head `90960e83993bea7b0505a7bb92c7593a0c1a8b54`；随后该独立 Codex 恢复证据经 PR #43 合入 main（merge `a433dda9496067cd63dcf75837076c95d7167c1d`）。本报告保留实验时点，不将当时状态冒充当前状态。

### 授权、测试与验收决策分层
| 阶段 | 本次可恢复结论 |
| --- | --- |
| 需求批准 | REQ-001 整体 `PROPOSED`，未获整体验收或全范围实施批准。历史需求映射、独立身份认证不足之处继续 UNKNOWN。 |
| 局部实施授权 | FA-T06 已有用户授权记录，只覆盖 Worktree 测试路径规范化、临时 Git 验证、必要回归和持续记录/集成；其余候选任务不因本实验获授权。 |
| 实现完成 | 实现提交 `026a25fdd9dd87813ddb458640915c6c4ff956bb`；PR #39 最终 head `605613e91e22c3f7ebda489f2f4c7cc2fd3040fc`。仅测试/记录改动，不是运行时重构。 |
| 历史测试通过 | `final-validation.txt` 明确绑定实现 SHA：定向 1 passed、进度 41 passed/10 subtests、全量 229 passed/38 subtests、Skill sync PASS、diff check PASS，各退出码 0；这是已有记录，本会话没有重新运行测试。 |
| 技术评审 | `fa-t06-closure.md` 记录独立 Reviewer 对最终实现/PR head 无阻断；不能据此推导 GitHub 账号正式批准或可信身份认证。 |
| 主线集成及 CI | GitHub 实时报告 PR #39 merged=true；Squash merge `9689fc60bc71778252fecabd9a401ef37e66ae43`。当前 main `acacf2a...` 的七项必需检查（base/contracts Python 3.11/3.12/3.13 与 document-contract）全部 completed/success；main 的 Docs/Python workflow 也 completed/success。 |
| 正式需求验收 | **未通过/未作决定**：已恢复工程子范围的实现、测试、评审和集成链，但没有 REQ-001 全部验收标准经项目责任方确认的证据；不得由 CI、任务 DONE 或本次恢复推导 VERIFIED。 |

### 历史失败、冲突及风险
- `StopIteration` 为旧 Worktree 路径字符串比较失败，已由 PR #39 对测试修复；缺少 `yaml` 造成的依赖收集失败在补齐声明依赖后重测通过。评审要求的 DIRTY 场景已补测。#40 首次文档通用性检查失败后修正文案，随后通过；均保留在既有报告，不删除失败史。
- `PROJECT_STATUS.md` 和 `HANDOVER.md` 的旧段落仍称“尚未修复/待CI/独立 ChatGPT 待验证”；这些是阶段快照。本次更新了 ChatGPT 恢复实验实际状态，但不回写覆盖旧段；即使本子范围成功，也不是跨宿主真实 Skill 自动加载或消费项目端到端使用证明。
- 实验时点 #43 尚未合入；之后 #43 先行集成。PR #44 对齐其主线后保留同一报告内两个独立宿主章节及各自基线，不覆盖 Codex 证据；没有重跑宿主实验或产品测试。
- 当前 GitHub 远程分支可列出，但本宿主未读取本机 worktree、未推送提交、脏树、其他设备成果；这些一律 UNKNOWN，而不是“没有”。版本号 0.1.0 不足以替代源码 SHA；历史分支尚有待定向对账的独有提交，不能自动清理或重做。

### 本次验收范围与下一步
- 本次实际完成：普通 ChatGPT 宿主识别、GitHub 插件读取/写入能力检查、依托仓库最小入口的产品/需求/工程/授权/历史测试/验收依据恢复，按单一现有报告追加真实结论。**可支持“独立 ChatGPT 从 GitHub 恢复工程状态与验收决策依据”这一子场景；不支持 REQ-001 整体验收通过的宣称。**
- 本次未运行产品测试、未操作本机 Git、未更改产品代码、Skill、schema、消费项目或 main。GitHub 分支/PR、回读及 PR CI 应单独核对，不把尚未发生或尚未完成的步骤写成完成。
- 本报告原始实验阶段的下一步是审查本 PR 与并行 #43。此后 PR #43 已先行合入，#44 在对齐主线时保留两份证据；当前真实消费项目应用及 REQ-001整体验收仍未由此证明，保留 `PROPOSED` 状态。

### 与独立 Codex 恢复记录的对账（后续）

本报告记录的 ChatGPT 实验固定基线为 `acacf2a116080f38267d52a9ff43f9bb2ad44878`，这是实验发生时的事实；不得将其改写为实验针对后续提交运行。PR #43 随后把独立 Codex 报告合入，merge commit 为 `a433dda9496067cd63dcf75837076c95d7167c1d`。PR #44 对齐该主线后，将两份宿主报告保留为本文件内各自独立章节，并更新 #43 已合并的状态。此对账仅处理记录冲突，没有重跑任何宿主恢复实验或产品测试。REQ-001 整体继续 `PROPOSED`。
