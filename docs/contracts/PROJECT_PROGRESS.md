# 原生协作进度关联记录 v1 / v2

本批用户授权完善“需求变更—任务—测试—提交”及主Agent状态更新。新增项目自有、Git可保存的.maef/progress.json，不创建数据库、不改现有SQLite task/lease状态，不替代正式任务/审批。它是协调记录，字段AUTHORIZED/DONE均非可信批准或正式验收。

## CLI及持久化接口

`maef progress init --project ROOT --project-id ID`显式创建 schema v2 空账本（revision=0、空 snapshot），已有文件拒绝覆盖。
`maef progress record --project ROOT --input SNAPSHOT.json --expected-revision N --note TEXT`显式写完整当前snapshot；原子替换一个文件，需非空note和匹配revision。v2 只替换当前snapshot并递增revision；v1 保持原行为，完整历史追加不变，直到项目所有者显式迁移。两种格式均保留 changes/tasks/tests ID、不允许删除 test ID 或改写已有测试证据；v2 的旧记录仍以测试ID、提交和 artifact 摘要留在当前状态对象中，不复制每次状态变更的完整快照。主Agent单点写，合作进程用.maef目录inode flock避免派生锁文件占数据路径；无框架数据库。拒绝时账本不变。
`maef progress migrate --project ROOT --to 2 --expected-revision N`是显式 v1→v2 迁移，不会由 init/check/recover/record 自动触发。迁移先完整读取 v1 当前状态，在 `.maef/progress.v1.backup.json` 原子保留原始字节和 SHA，再原子替换主账本；revision 与当前 snapshot 保持不变。备份已存在但内容不相同时拒绝。迁移后可用 `maef progress rollback --project ROOT`恢复原件；仅当备份SHA与v2中绑定值相同，且revision、project_id和当前状态仍与备份相同（迁移后没有新增进度记录/状态改写）才允许回退，避免丢弃新状态。若迁移替换中断，原账本仍可读，匹配备份可安全复用后重试。消费项目不得自动迁移，需项目所有者按自身规则显式执行。

v1 顶层字段为 `schema_version/project_id/revision/history`；v2 顶层字段为 `schema_version/project_id/revision/snapshot/last_note/migration_backup_sha256`。新建v2的迁移摘要字段为空；从v1迁移后绑定精确备份SHA。v2 不包含 revision 快照数组。若状态检查已有缺失Git对象、旧失败或证据问题，迁移会原样保留该当前状态，并在迁移结果中返回 `source_state_status=INVALID_PRESERVED` 和问题列表，不会将其升级为有效。迁移是格式操作，不等于 check/recover 或正式验收通过。
`maef progress check --project ROOT`和`recover --project ROOT`只读，不初始化目录/数据库，不执行记录中的测试命令或重放外部操作。JSON含exit_code：有效0、证据/关联不一致1、读取/结构错误2。record无效输入抛MAEFError由CLI映射exit2。

`maef progress recover --project ROOT --summary`提供同一次恢复结果的精简JSON展示，保留退出码、记录状态、检查点、任务阶段、测试结果及证据引用、失效项、错误、分支/worktree、可见的远端/主线信息、交接摘要和正式验收未知状态；省略字段由`omitted_detail_sections`列出。该选项不跳过校验、不改变恢复结果或退出码，也不表示证据已被人工复核。遇到未决冲突或需要历史提交/工件细节时，去掉`--summary`读取完整结果，并按需读取对应文件。

`maef progress recover --project ROOT`是跨会话的统一只读恢复入口。即使没有`.maef/progress.json`，也会返回当前仓库、分支/HEAD、脏文件、本地分支、worktree、已缓存远程跟踪分支及其本地 ahead/behind、最近交接/状态记录和项目验收入口；此时状态为`RECOVERY_INFO_ONLY`，不会把“没有账本”解释为“没有成果”。本地 refs 仅是本机缓存，不是实时远程状态；`FETCH_HEAD`时间是仓库级最近fetch时间，无法确定对应remote，也不能证明远端当前值。无 upstream 的提交以已知remote refs为比较基准，字段会明确标注该边界。所有本地和缓存远程开发分支均参与候选扫描；worktree路径需确认属于同一Git common-dir。

只有显式加`--remote`才尝试通过已安装且已认证的`gh`读取 GitHub PR（只读列表查询）。网络、权限或CLI不可用时，本地恢复照常返回，PR状态标为未知；工具不会主动fetch、切分支、改文件、推送、合并、删除或更改账本。远程分支及其他设备上尚未同步的 worktree/提交无法凭空发现，交接引用找不到时也只提示待核对，不证明成果不存在。

结果分别呈现实际开发、远程同步、已知主线集成、正式验收；主线部分列出已知main refs相对当前HEAD的新增提交标题，便于找到已经集成的成果。集成判定同时识别祖先关系、squash patch等价，以及PR精确head SHA；同名旧PR或PR查询截断不能被当作当前head已合入。交接和状态分别读取根目录与`.maef/`入口，按标题日期和修改时间选最新并同时返回来源；同一行出现分支和提交时核对其是否属于该分支历史。测试证据按测试提交与任务实现提交比对，并结合代码变化标记过期。授权来源和验收文件只作为引用，不认证批准、不推导正式验收。必须在行动前读取原文并按项目规则确认权限。无progress账本时仍可定位Git成果，但`ready_to_resume=false`且不给执行授权。

Python模块src/maef/progress.py函数：initialize(project,project_id)、record(project,input_path,expected_revision,note)、check(project)、recover(project)、migrate(project,to_version,expected_revision)、rollback(project)，返回含exit_code的dict，初始化/写入错误可抛MAEFError。项目须是已有Git根。完整Git提交均40位SHA且对象实际存在。只允许安全的项目内证据普通文件，拒绝越界/链接；不执行项目hooks、记录命令或模型。单文件上限16MiB；v1仍最多1024历史修订，v2仅限制当前文件大小而不保留无界快照历史；超限明确拒绝，不自动删当前证据；解析异常应清晰报错而非traceback。

## snapshot字段（v1/v2共用，所有字段必需）

- changes：按ID索引object；每项恰为title、source_ref（非空字符串）、status（PROPOSED/AUTHORIZED）。source_ref是用户消息/文档定位，不认证授权；不能把提案自动改批准。
- tasks：按ID索引object；必需字段为title、change_ids、dependencies、allowed_paths、owner、run_id、stage、implementation_commit、required_tests；可选字段`verification_inputs`为非空安全相对fnmatch路径模式列表。ID为非空ASCII字母数字/下划线/短横线；change_ids/dependencies/required_tests为唯一ID列表；allowed_paths为非空安全相对fnmatch模式（禁止绝对/..），owner和run_id为非空；stage=PLANNED/READY/IN_PROGRESS/VERIFYING/DONE/BLOCKED/CANCELLED；implementation_commit可null或真实SHA。
- tests：按ID索引object；每项恰为task_ids、commit、command（非空字符串数组）、result（PASS/FAIL/NOT_RUN）、exit_code、artifact。PASS必须exit0，FAIL必须非零整数，二者需要真实commit及artifact={path,sha256}匹配真实文件；NOT_RUN必须exit_code/commit/artifact均null。task_ids非空唯一且实际存在。历史test ID不可被改写，复跑使用新ID保留失败。
- checkpoint：可null；非null时恰为coordinator、run_id、head_commit、current_task（可null）、next_action、blockers（字符串数组）。coordinator/run_id/next_action非空，head_commit真实SHA，current_task存在。

changes/tasks/tests不可删除旧ID；v1修改状态时保留旧完整快照，v2仅覆盖当前快照但保留实体记录。所有引用必须存在，依赖无环。READY/IN_PROGRESS/VERIFYING/DONE的变更须AUTHORIZED且依赖任务DONE。DONE需非空implementation_commit和required_tests，且所需测试记录须关联该task；`check`不要求这些测试当前PASS或commit匹配，也不因此改写任务阶段。它只检查记录结构、引用和工件摘要，不证明测试真的被执行或需求已正式验收。`recover`另行判断原始测试事实及其对当前实现的适用性。

测试记录保留原始 result、commit 和 artifact 引用。`allowed_paths`只表达任务可写范围，不参与测试适用性判断。`verification_inputs`表达任务直接依赖的验证输入，不是代码依赖图；有已声明输入时，recover在实现提交至当前HEAD或工作区的变化命中输入模式时标记`STALE`，未命中时的`CURRENT`仅表示“按该任务声明未发现匹配变化”。MAEF不证明声明完整，也不认证其审批主体；任务设计者及项目评审须确认它覆盖批准需求、接口和验收的直接输入。声明来源/完整性未经核实时，不能依赖`CURRENT`放行，应保留未知并做针对性影响复核。旧任务没有该声明且存在变化时标记`UNKNOWN_NEEDS_REVIEW`，不能推断为当前或过期。Git差异不可读取时同样为UNKNOWN。任务阶段（包括DONE）、测试原始结果、测试适用性、PR集成和正式验收分别输出，recover不改写这些事实。

recover按`task.required_tests`判断当前要求的测试：原始FAIL始终列为`failed_tests`，不伪装成过期；未解决且仍影响当前恢复的测试列为`unresolved_tests`。结果为PASS但提交不匹配则适用性为`STALE`或`UNKNOWN_NEEDS_REVIEW`。所需测试缺少当前适用证据时继续阻断恢复。未被当前任务要求的旧测试，如果所有关联任务都有新的、匹配当前实现且当前适用的PASS测试，则标为`SUPERSEDED`，在test_evidence中继续展示旧结果/证据及`superseded_by`，但不作为当前阻塞；旧失败在有当前有效替代测试后也仅作为可追溯历史，仍保留在`failed_tests`中。旧证据没有有效替代且仍失败/过期时继续阻断。多任务共享测试必须对每个关联任务均有当前有效替代证据，才可标为已替代。摘要和完整恢复结果使用相同判定。

## 恢复与主Agent约定

check核对当前snapshot结构、引用、提交和证据；v1还校验整段旧history和保留关系。recover额外读取当前HEAD/工作区，不写入；输出任务阶段、任务验证状态、原始测试结果、证据适用性、checkpoint下一步和blockers。对每个已有implementation_commit的task，用git diff --name-only实现SHA→当前HEAD及工作区变动，与可选`verification_inputs`模式匹配；命中已声明输入则标`STALE`，未命中则为`CURRENT`，存在变化但缺少声明或Git差异不可读则为`UNKNOWN_NEEDS_REVIEW`。`allowed_paths`不参与此判定。元数据单独提交不自动作废有效证据；无checkpoint必须标明不能恢复，不假造下一步。recover的所有错误响应（含结构或读取错误2）都须显式ready_to_resume=false、revalidation_required=true。任何缺失/篡改证据或未解决stale/unknown均不应报告可直接继续；ready_to_resume仅表示记录/工作区一致，不构成执行授权。

主Agent在接收需求变化、分工/接口变化、测试结束、实现提交、阻塞、交接和结束时更新记录。只在发生有意义进展时记录；先收集子Agent准确提交/命令/退出码/证据，再写账本，不能从“完成”自述推导PASS。更新需expected-revision，冲突后重读，不盲目覆盖。未提交实现不能写已验证DONE；先保存差异并保持IN_PROGRESS/BLOCKED，稳定实现提交后再关联测试。记录提交可后于实现提交，不要求证据自包含自身SHA。

沿用现有TASK/STATUS/WORKLOG/HANDOVER：填写变更/任务/测试/实现SHA与progress revision引用，不维护第二套自动状态机。账本是原生协调记录；若项目已有数据库正式状态权威，继续遵循它，不能以本记录冒充已领取或验收。已有project-sidecar引用变化仍按原规则报告，不能手改部署锁消除漂移。

边界：Unix本地合作文件锁，不宣称Windows、网络文件系统或断电事务保证。输入、v1历史和单文件大小有明确上限；超限应先保留归档再受控处理。检查不是可信安全审批或签名证明；新 init 使用 v2，但不会自动迁移任何已有项目账本。v2 不提供逐 revision 审计，历史状态需按需从 Git/PR/CI/项目证据恢复；项目必须保留重要未解决失败和当前有效证据引用。
