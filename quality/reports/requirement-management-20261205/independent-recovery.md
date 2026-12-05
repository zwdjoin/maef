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


## 2026-12-05 独立 ChatGPT 宿主真实恢复核验（本次，待 PR 集成）

### 宿主和权限事实
- 实际交互界面是普通 ChatGPT 聊天，不是 Codex Desktop/CLI/Cloud 执行会话；本会话直接调用已连接的 GitHub 插件，未调用 Codex。此结论基于当前会话宿主和工具实际执行；未执行 MAEF Skill 自动发现/加载探针，不推断其他宿主支持情况。
- GitHub 插件 `get_repo(zwdjoin/maef)` 成功：公开仓库、默认 `main`、连接账号 `zwdjoin`、pull/push/admin 权限均为 true；`get_user_login` 返回 `zwdjoin`。远端分支创建由 GitHub 连接器执行并成功；不代表具有本机 Git worktree 权限。
- 恢复基线：远端 `main` 为 `acacf2a116080f38267d52a9ff43f9bb2ad44878`，系已集成 #42 后的状态。记录分支 `docs/chatgpt-host-recovery-20261205` 直接从此 SHA 建立。与此前独立 Codex 恢复实验严格区分。没有使用其他会话记忆或本地项目目录。

### 实际读取范围及恢复结论
- 最小恢复入口依次为 `AGENTS.md`、`CONTEXT.md`、`PROJECT_STATUS.md`、`HANDOVER.md`；按其指引补读 `docs/requirements/README.md` 的 REQ-001、`management/tasks/DEVLOOP-001-实施与验收计划.md` 的 FA-T06、`fa-t06-closure.md`、`final-validation.txt`、`github-integration.json` 和已有 `independent-recovery.md`；补读仓库 Skill、愿景及架构的直接入口。仅定向查 PR #39/#43、主线和 PR 检查；没有全量扫描源码。
- 产品目标：项目无关的原生多 Agent 协作 Skill 与少量确定性工程工具，用于支撑可运行、可测试、可验证的产品交付。项目自己的需求、架构、授权和正式验收不由 MAEF 自动取代。现有记录描述知识捕获/提案、任务/租约、进度恢复、需求只读检查、契约/范围校验与受控部署；并非本次对全部代码或宿主 Skill 加载的验证。
- 最近集成成果：PR #33 需求只读校验与状态分层；#35 INVALID 进程退出码；#37 持续记录规则；#39 在明确局部授权内修复 Worktree 测试路径别名并增加 clean/dirty 夹具；#40/#41 后续集成检查点；#42 独立 Codex 恢复记录。#43 是独立 Codex 验收决策恢复证据 PR，实时仍 OPEN，head `90960e83993bea7b0505a7bb92c7593a0c1a8b54`，不当作 main 已集成内容。本次不覆盖或重演 #43。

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
- #43 仍 OPEN，即使其自身必需 CI 成功，也不能冒称已集成；#43 已扩充同一报告和需求/状态文件，本分支基于 main，不包含 #43 未合并修改。两 PR 后续需检查增量差异、避免并发覆盖，再分别审查/集成。
- 当前 GitHub 远程分支可列出，但本宿主未读取本机 worktree、未推送提交、脏树、其他设备成果；这些一律 UNKNOWN，而不是“没有”。版本号 0.1.0 不足以替代源码 SHA；历史分支尚有待定向对账的独有提交，不能自动清理或重做。

### 本次验收范围与下一步
- 本次实际完成：普通 ChatGPT 宿主识别、GitHub 插件读取/写入能力检查、依托仓库最小入口的产品/需求/工程/授权/历史测试/验收依据恢复，按单一现有报告追加真实结论。**可支持“独立 ChatGPT 从 GitHub 恢复工程状态与验收决策依据”这一子场景；不支持 REQ-001 整体验收通过的宣称。**
- 本次未运行产品测试、未操作本机 Git、未更改产品代码、Skill、schema、消费项目或 main。GitHub 分支/PR、回读及 PR CI 应单独核对，不把尚未发生或尚未完成的步骤写成完成。
- 下一步首先审查本 PR 与并行 #43 的增量差异和 CI；正式合并需按实际授权、review 和仓库门禁决策。之后仅在对应项目有明确授权时选择真实消费项目需求追溯/跨宿主接管的小场景；没有证据可自动启动其他候选编码任务。保留 REQ-001 `PROPOSED`、未知授权、未证明验收及本机未同步状态。
