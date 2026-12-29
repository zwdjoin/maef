# 原生协作进度关联记录 v1 / v2 / v3

本批用户授权完善“需求变更—任务—测试—提交”及主Agent状态更新。新增项目自有、Git可保存的.maef/progress.json，不创建数据库、不改现有SQLite task/lease状态，不替代正式任务/审批。它是协调记录，字段AUTHORIZED/DONE均非可信批准或正式验收。

## CLI及持久化接口

`maef progress init --project ROOT --project-id ID [--schema-version 2|3]`显式创建空账本，已有文件拒绝覆盖。新账本默认使用 schema v3；需要保留旧格式时可显式传入 `--schema-version 2`。已有 v1/v2 项目不会因 init、check 或 recover 自动转换；升级格式必须由项目所有者明确执行 `progress migrate`，并保留备份及受保护回退。v2 的 revision/snapshot 及既有迁移/回退语义不变。
`maef progress record --project ROOT --input SNAPSHOT.json --expected-revision N --note TEXT`显式写完整当前snapshot；原子替换一个文件，需非空note和匹配revision。v2 只替换当前snapshot并递增revision；v1 保持原行为，完整历史追加不变，直到项目所有者显式迁移。两种格式均保留 changes/tasks/tests ID、不允许删除 test ID 或改写已有测试证据；v2 的旧记录仍以测试ID、提交和 artifact 摘要留在当前状态对象中，不复制每次状态变更的完整快照。主Agent单点写，合作进程用.maef目录inode flock避免派生锁文件占数据路径；无框架数据库。拒绝时账本不变。
`maef progress migrate --project ROOT --to 2|3 --expected-revision N`是显式格式迁移，不会由 init/check/recover/record 自动触发。v1→v2 沿用原规则。v1/v2→v3 先保留 `.maef/progress.pre-v3.backup.json` 原始字节和摘要，再将任务与测试写入 `.maef/progress/tasks/<TASK-ID>.json`、`.maef/progress/test-runs/<TEST-ID>.json`；完成文件及迁移清单后，最后切换项目清单。中断时旧清单仍是权威，可对相同源重试；已有目标只在字节与预期完全一致时复用。`.maef/progress.migration.json`记录源摘要与迁移生成文件摘要。`rollback`仅在源备份、迁移清单、项目级revision和所有生成文件都与迁移时一致时恢复原账本并清理这些文件；检测到后续任务更新、额外文件、摘要不符或用户修改即拒绝，保留当前数据。该顺序不是多文件原子事务。消费项目不得自动迁移，需项目所有者显式执行。

v1 顶层字段为 `schema_version/project_id/revision/history`；v2 顶层字段为 `schema_version/project_id/revision/snapshot/last_note/migration_backup_sha256`。新建v2的迁移摘要字段为空；从v1迁移后绑定精确备份SHA。v2 不包含 revision 快照数组。若状态检查已有缺失Git对象、旧失败或证据问题，迁移会原样保留该当前状态，并在迁移结果中返回 `source_state_status=INVALID_PRESERVED` 和问题列表，不会将其升级为有效。迁移是格式操作，不等于 check/recover 或正式验收通过。
`maef progress check --project ROOT`和`recover --project ROOT`只读，不初始化目录/数据库，不执行记录中的测试命令或重放外部操作。JSON含exit_code：有效0、当前证据/关联不一致1、读取/结构错误2。record无效输入抛MAEFError由CLI映射exit2。

v1/v2/v3检查会区分当前所需证据问题和不再被任何任务 `required_tests` 引用的历史测试证据完整性问题。当前所需测试的提交对象缺失、工件缺失或摘要不符仍为阻断错误；未被当前要求的历史测试如果提交对象已不可用或原工件已变化/缺失，则保留原始记录并通过 `historical_evidence_warnings` 报告，不使新的验证周期整体失效。此时 `check.status` 为 `VALID_WITH_HISTORICAL_WARNINGS`、`exit_code=0`；任务/证据结构、ID索引、快照、路径安全、当前实现提交和当前所需证据仍按原契约校验。警告不是历史记录完整的证明，也不把原结果改成当前适用。

当v3任务的旧必需测试因输入基准或实现提交变化而不再适用时，项目授权者/负责Agent可在一次 `task-record` 中记录新实现提交与验证输入，并将旧 `required_tests` 置空，保持项目权威阶段不变；随后以新测试ID追加实际运行结果和不可变输出工件，再通过新的 `task-record` 将新ID设为必需。不能复用旧ID、替换旧结果或伪造历史快照。每步使用当前任务revision；缺少可验证的新提交/测试输入时保留未知。此工作流不批准任务、不改变验收，也不使历史完整性警告消失。

schema v3 将唯一当前任务对象拆到任务文件，每任务独立单调revision；测试运行文件采用 create-only，ID不可覆盖。`.maef/progress.json`只保存项目变更和检查点，不复制任务状态或测试事实。任务主体在 `.maef/progress/tasks/<TASK-ID>.json`，测试事实在 `.maef/progress/test-runs/<TEST-ID>.json`；`task-index/`和`test-index/`仅保存ID与首次创建摘要，不复制可变任务状态。ID索引可发现被删除、漏登记或中断创建的对象；创建操作先原子写索引，再写对象。若进程在两步间中断，check/recover会报告对象缺失；使用相同ID及摘要一致的初始内容重试可完成，换内容会被拒绝。索引按ID分文件，不形成一个全局任务清单。

任务文件格式为`{"schema_version":1,"project_id":"…","task_id":"TASK-1","revision":1,"task":{…}}`。新建时expected revision为0，成功后文件revision为1；更新需匹配现有revision并仅原子替换该任务文件。`TASK.json`是单个task对象，字段约束沿用下方task契约。测试文件格式为`{"schema_version":1,"project_id":"…","test_id":"TEST-1","test":{…}}`；`TEST.json`是单个test对象，字段约束沿用下方test契约；ID不可覆盖，索引绑定首次完整文件摘要。项目文件只含`schema_version/project_id/revision/changes/checkpoint/migration_backup_sha256/migration_manifest_sha256`；`PROJECT.json`恰为`{"changes":{…},"checkpoint":…}`。通过`progress task-record --task-id ID --expected-revision N --input TASK.json`更新单个任务，`progress test-record --test-id ID --input TEST.json`新增测试事实，`progress project-record --expected-revision N --input PROJECT.json --note TEXT`只更新项目级变更/检查点。输入结构/引用错误与陈旧revision返回JSON ERROR/退出码2且不替换对象；缺失或摘要异常由check报INVALID/ERROR并阻止全项目ready。旧`progress record`仅适用于v1/v2；面对v3会明确拒绝并提示对应入口。读取命令聚合文件以保持现有恢复JSON视图兼容。

v3 写入仍使用现有本机 `.maef` 目录 `flock` 串行化短临界区；revision 在任务文件本地比较，不同任务不会因全局任务revision冲突，但写入不会并行执行。Git worktree/克隆各自持有文件副本，不构成跨worktree/设备互斥或远端CAS；并行分支靠 Git 检出、差异审查和合并处理。同任务陈旧revision拒绝覆盖。`recover`新增`task_recovery`及`task_revisions`，按任务列出阶段、输入适用性、所需测试和局部阻塞；其他无关任务的历史问题不推导该任务失败。这是信息报告，不授予执行权；全项目`ready_to_resume`仍由全局账本/检查点及所有未决证据控制。

Git 不保存空目录。首次在已提交的 v3 账本 worktree 中写入测试记录时，若 `test-runs/` 与 `test-index/` 均缺失，且 Git 索引确认这两个目录下没有已跟踪记录，`test-record` 会重建空目录后继续写入；若只缺一侧、索引中已有记录或 Git 查询失败，则拒绝写入并要求先检查数据，不会将缺失的已提交测试状态当作空项目。

`maef progress recover --project ROOT --summary`提供同一次恢复结果的精简JSON展示，保留退出码、记录状态、检查点、任务阶段、测试结果及证据引用、失效项、错误、分支/worktree、可见的远端/主线信息、交接摘要和正式验收未知状态；省略字段由`omitted_detail_sections`列出。该选项不跳过校验、不改变恢复结果或退出码，也不表示证据已被人工复核。遇到未决冲突或需要历史提交/工件细节时，去掉`--summary`读取完整结果，并按需读取对应文件。

`maef progress tasks --project ROOT [--task-id ID ...] [--format json] [--limit N] [--offset N] [--evidence-limit N] [--max-bytes N]`提供版本化（`query_schema_version: 1`）、纯只读的任务投影。支持 progress ledger v1/v2/v3：v1/v2 使用当前有效 snapshot（v1 latest history entry），v3 使用带索引的 task/test records。JSON包含账本版本/revision、任务来源引用、原样任务stage、title、dependencies、change/requirement来源引用、implementation commit、声明的PR、所需测试ID、与该任务关联的测试结果/工件/快照及本地适用性诊断。字段缺失用`null`和`state: NOT_PROVIDED`表示；当前task契约没有description时为`NOT_PROVIDED_BY_LEDGER_SCHEMA`，不得从其他摘要推导。显式PR与集成信息不查询远端，测试集成显示`NOT_QUERIED`。返回值不生成授权、批准或正式验收。

查询结果区分`NO_LEDGER`、`EMPTY`、`NO_MATCHES`、`UNSUPPORTED_VERSION`、`MISSING_RECORDS`、`MALFORMED`、`OUTPUT_LIMIT`及正常/校验问题状态。默认每页最多50个task、每task最多50条关联test、1MiB JSON；上限分别100、100、4MiB，超过字节上限返回小型`OUTPUT_LIMIT`响应并提示缩小范围。使用重复`--task-id`筛选；同project path由progress的Git-root与v3 project_id/索引检查隔离。该命令不创建数据库、不初始化其他任务存储、不写账本、不修改任务阶段或Git refs。

`maef progress recover --project ROOT`是跨会话的统一只读恢复入口。即使没有`.maef/progress.json`，也会返回当前仓库、分支/HEAD、脏文件、本地分支、worktree、已缓存远程跟踪分支及其本地 ahead/behind、最近交接/状态记录和项目验收入口；此时状态为`RECOVERY_INFO_ONLY`，不会把“没有账本”解释为“没有成果”。本地 refs 仅是本机缓存，不是实时远程状态；`FETCH_HEAD`时间是仓库级最近fetch时间，无法确定对应remote，也不能证明远端当前值。无 upstream 的提交以已知remote refs为比较基准，字段会明确标注该边界。所有本地和缓存远程开发分支均参与候选扫描；worktree路径需确认属于同一Git common-dir。

只有显式加`--remote`才尝试通过已安装且已认证的`gh`读取 GitHub PR（只读列表查询）。网络、权限或CLI不可用时，本地恢复照常返回，PR状态标为未知；工具不会主动fetch、切分支、改文件、推送、合并、删除或更改账本。远程分支及其他设备上尚未同步的 worktree/提交无法凭空发现，交接引用找不到时也只提示待核对，不证明成果不存在。

结果分别呈现实际开发、远程同步、已知主线集成、正式验收；主线部分列出已知main refs相对当前HEAD的新增提交标题，便于找到已经集成的成果。集成判定同时识别祖先关系、squash patch等价，以及PR精确head SHA；同名旧PR或PR查询截断不能被当作当前head已合入。交接和状态分别读取根目录与`.maef/`入口，按标题日期和修改时间选最新并同时返回来源；同一行出现分支和提交时核对其是否属于该分支历史。测试证据按测试提交与任务实现提交比对，并结合代码变化标记过期。授权来源和验收文件只作为引用，不认证批准、不推导正式验收。必须在行动前读取原文并按项目规则确认权限。无progress账本时仍可定位Git成果，但`ready_to_resume=false`且不给执行授权。

Python模块`src/maef/progress.py`提供initialize、record、task_record、test_record、project_record、check、recover、migrate、rollback入口，返回含exit_code的dict，初始化/写入错误可抛MAEFError。项目须是已有Git根。完整Git提交均40位SHA且对象实际存在。只允许安全的项目内证据普通文件，拒绝越界/链接；不执行项目hooks、记录命令或模型。单文件上限16MiB；v1仍最多1024历史修订，v2/v3不保留无界快照历史；超限明确拒绝，不自动删当前证据；解析异常应清晰报错而非traceback。

## snapshot字段（v1/v2共用，所有字段必需）

- changes：按ID索引object；每项恰为title、source_ref（非空字符串）、status（PROPOSED/AUTHORIZED）。source_ref是用户消息/文档定位，不认证授权；不能把提案自动改批准。
- tasks：按ID索引object；必需字段为title、change_ids、dependencies、allowed_paths、owner、run_id、stage、implementation_commit、required_tests；`verification_inputs`可缺失、显式为空数组或为非空安全相对fnmatch路径模式列表，分别表示NOT_DECLARED、DECLARED_EMPTY、DECLARED；缺失不得按空数组处理。可选`pull_requests`为任务关联列表，每项含`repository`（`owner/name`）、正整数`number`和预期`base_branch`；旧任务缺字段时不迁移。恢复时只用显式远端查询取得的实时PR数据及对应提交列表判定，不从标题/分支推断关联；PR状态不会自动改变任务阶段、测试结果或验收。内部生成的`verification_revision`为非负整数，旧记录可缺失并按legacy 0读取，不由调用方设置或回退。ID为非空ASCII字母数字/下划线/短横线；change_ids/dependencies/required_tests为唯一ID列表；allowed_paths为非空安全相对fnmatch模式（禁止绝对/..），owner和run_id为非空；stage=PLANNED/READY/IN_PROGRESS/VERIFYING/DONE/BLOCKED/CANCELLED；implementation_commit可null或真实SHA。
- tests：按ID索引object；原始字段为task_ids、commit、command（非空字符串数组）、result（PASS/FAIL/NOT_RUN）、exit_code、artifact。新记录由 MAEF 补充`test_contract_version: 1`及不可变`evidence_snapshot`；旧记录可缺少这两字段并保持原值。PASS必须exit0，FAIL必须非零整数，二者需要真实commit及artifact={path,sha256}匹配真实文件；NOT_RUN必须exit_code/commit/artifact均null。task_ids非空唯一且实际存在。历史test ID不可被改写，复跑使用新ID保留失败。

`test_contract_version`的当前写入常量为1；工具读取并校验受支持版本集合。新写入只用当前常量；已知不兼容版本的证据为`STALE`，未知版本为`UNKNOWN_NEEDS_REVIEW`，不得按当前处理。
- checkpoint：可null；非null时恰为coordinator、run_id、head_commit、current_task（可null）、next_action、blockers（字符串数组）。coordinator/run_id/next_action非空，head_commit真实SHA，current_task存在。

changes/tasks/tests不可删除旧ID；v1修改状态时保留旧完整快照，v2仅覆盖当前快照但保留实体记录。所有引用必须存在，依赖无环。READY/IN_PROGRESS/VERIFYING/DONE的变更须AUTHORIZED且依赖任务DONE。DONE需非空implementation_commit和required_tests，且所需测试记录须关联该task；`check`不要求这些测试当前PASS或commit匹配，也不因此改写任务阶段。它只检查记录结构、引用和工件摘要，不证明测试真的被执行或需求已正式验收。`recover`另行判断原始测试事实及其对当前实现的适用性。

测试记录保留原始 result、commit 和 artifact 引用。`allowed_paths`只表达任务可写范围，不参与测试适用性判断。`verification_inputs`表达任务直接依赖的验证输入，不是代码依赖图；状态由字段唯一派生：缺字段为`NOT_DECLARED`、`[]`为`DECLARED_EMPTY`、非空安全路径模式列表为`DECLARED`。无法读取/解析/确认来源时，恢复侧派生为`UNKNOWN`；新 Test Record 快照不得由调用方序列化或伪造`UNKNOWN`，若写入入口无法确认有效任务记录则拒绝写入。`NOT_DECLARED`和`UNKNOWN`不能直接判为`CURRENT`。明确空声明只表示没有外部输入声明，仍须检查测试提交、结果及其他适用性依据。MAEF不证明声明完整，也不认证审批主体；任务设计者及项目评审须确认它覆盖批准需求、接口和验收的直接输入。

每条新建且已执行的PASS/FAIL Test Record由写入工具生成不可变`evidence_snapshot`；`NOT_RUN`不表示发生过测试执行，不生成执行快照。`test_contract_version: 1`使用`schema_version: 1`并要求测试执行`source_commit`与每个关联任务的`implementation_commit`精确相等。版本2使用`schema_version: 2`，分别记录Task `implementation_commit`和Test Record `source_commit`（即真实测试执行commit），并只接受实现commit是执行commit祖先的情况；无法证明Git祖先关系或实现commit为空时拒绝记录。这样后代Task分支可在不改写父Task实现SHA的情况下记录实际重验。恢复时还要求执行commit是当前HEAD祖先，且执行commit之后没有声明验证输入变化；不相干路径变化不使该测试过期。版本1历史快照继续按原有精确匹配语义读取，不改写或自动升级。版本2另保存不可变测试定义摘要（task_ids和command）及可选SHA-256 `environment_fingerprint`；缺少指纹明确为`NOT_DECLARED`，MAEF不会推断运行环境相同。调用方不得提供或伪造`evidence_snapshot`。

两种版本都绑定Task Revision、verification revision、实现SHA、验证输入声明和值摘要、可重算verification basis摘要及显式依赖闭包。snapshot状态只能由有效Task Record得到`NOT_DECLARED`、`DECLARED_EMPTY`或`DECLARED`；UNKNOWN是恢复时派生结果，不得写入新快照。`task_revision`在v3是实际task文件revision；v1/v2是实际ledger revision与该task规范化SHA-256的legacy引用，不伪称旧格式具有任务级revision。`dependencies`保存关联任务在账本显式依赖DAG中的完整传递上游闭包；每项绑定当时的revision token、verification revision、实现SHA、基准摘要及直接依赖ID。它只表示显式任务依赖，不是代码依赖图。输入摘要包括状态和值，故缺字段、空数组和非空数组摘要不同。`verification_basis`的摘要由title、change_ids、dependencies、implementation_commit及输入声明构成，required_tests仅表示测试关联且不纳入摘要。v3 task普通阶段更新可增加Task Revision但不递增`verification_revision`。

后续验证基准变化会递增`verification_revision`；旧证据保持失效，即使声明后来改回旧值也不能重新 CURRENT。v1/v2/v3受支持写入路径在锁内读取当前权威记录、按当前值计算修订号并覆盖调用方提供的计数；v1/v2旧记录缺字段按0建立当前legacy基线，不声称证明上线前历史。此保证不覆盖手工改文件或跨worktree/设备并发。恢复依据快照中的原始输入模式检查测试提交之后的变化，不以当前任务缩窄后的声明追溯扩大旧测试范围。

历史 Test Record 无快照时保留原始 PASS/FAIL/NOT_RUN、提交及 artifact，不合成历史快照；适用性为`UNKNOWN_NEEDS_REVIEW`，PASS不得改写为FAIL。重跑必须创建新的 Test ID。`STALE`、`UNKNOWN_NEEDS_REVIEW`和`NEEDS_REVALIDATION`是适用性结论，不覆盖原始执行结果。代码、测试契约或上游依赖变化按快照及现有依赖图传播；无关文档变化不自动使全部证据失效。Git差异不可读取或关系来源无法确认时为UNKNOWN。任务阶段（包括DONE）、测试原始结果、测试适用性、PR集成和正式验收分别输出，recover不改写这些事实。

recover按`task.required_tests`判断当前要求的测试：原始FAIL始终列为`failed_tests`，不伪装成过期；未解决且仍影响当前恢复的测试列为`unresolved_tests`。版本1要求实现SHA与测试SHA精确匹配；版本2允许实现commit为测试执行commit的祖先，并要求测试执行commit为当前HEAD祖先、执行后验证输入未变化。恢复结果分别输出是否精确匹配、执行关系、输入适用性、测试定义摘要和环境指纹；未声明环境保持显式未知。所需测试缺少当前适用证据时继续阻断恢复。一个Task的验证输入虽在其实现commit后变化，但其当前required_tests均有适用的PASS重验时，任务输入状态标记`REVALIDATED_BY_CURRENT_REQUIRED_TESTS`，不再单独阻断；没有这些测试时仍以`VERIFICATION_INPUT_CHANGED`阻断。未被当前任务要求的旧测试，如果所有关联任务都有新的当前适用PASS测试，则标为`SUPERSEDED`，在test_evidence中继续展示旧结果/证据及`superseded_by`，但不作为当前阻塞；旧失败仍保留在`failed_tests`中。多任务共享测试必须对每个关联任务均有当前有效替代证据，才可标为已替代。摘要和完整恢复结果使用相同判定。

SQLite Task API 的 `verify` 和 `finish` 复用该恢复结果作为服务端完成门禁：两者必须收到 Progress Test ID；该记录必须关联同 ID 的 Progress task、被该任务列为 required test、原始结果为 PASS 且状态为 `REQUIRED_CURRENT`。`finish` 还要求其 artifact 路径与传入证据路径一致。每次操作都重新核验，因此 `verify` 后实现或证据变化会使 `finish` 拒绝；缺少、无法读取、过期或未知的记录均 fail closed。该核验不把 `execution_candidate` 当作授权，也不要求或写入新的 SQLite 表；Task Engine 仍是租约/执行状态权威，Progress 仍是测试记录权威。Progress task 与 Task Engine task 必须使用相同 ID 才能建立此关联。

## 输入声明修订与测试快照 v1

本节对前文措辞作统一限定并优先适用：仅已执行的 PASS/FAIL Test Record 生成执行快照，`NOT_RUN`不生成；快照记录账本显式依赖 DAG 的完整传递上游闭包，每项含直接依赖 ID。前文“直接依赖”若用于快照生成或适用性比较，均应理解为该完整闭包；这里只覆盖显式任务依赖，不代表代码级依赖图。

依赖快照保存测试关联任务在现有 DAG 中的完整传递上游集合，并为每个上游保存其当时的直接上游 ID；恢复时比较所有传递上游的修订、实现提交及验证基准。依赖图变化使原证据适用性为 `STALE`，不使账本结构检查失败。此传播仅覆盖显式任务依赖，不推断代码级依赖。

本节为前文快照字段说明的精确定义：`verification_revision`不包含`required_tests`；快照依赖表为传递闭包，表中每项带其当时的直接依赖ID列表。旧测试记录不会被本节规则补造快照。

`verification_revision`由受支持的写入入口维护。验证基准由任务title、change_ids、dependencies、implementation_commit及`verification_inputs`的存在状态和值构成；`required_tests`只关联测试记录，不作为测试输入基准，避免记录测试后再补任务关联导致证据立即失效。新建任务缺字段时按0初始化；基准变化时递增，基准未变时保持；用户输入的值由工具重新计算覆盖，不得使它回退或绕过递增。阶段、owner、run_id、allowed_paths、required_tests等非基准变化不递增。v1追加、v2整体快照更新及v3 task-record均遵循相同语义。手工改账本及跨worktree/设备并发不在单调保证范围内。

新建且已执行的 PASS/FAIL Test Record 包含`test_contract_version: 1`及`evidence_snapshot: {schema_version:1, source_commit, tasks:{TASK-ID:{task_revision, verification_revision, implementation_commit, verification_inputs_state, verification_inputs, verification_inputs_sha256, verification_basis, verification_basis_sha256, dependencies}}}`；`NOT_RUN`不生成执行快照。`source_commit`必须等于外层Test Record的`commit`及每个关联任务当时的`implementation_commit`。每个关联task的`task_revision`为v3实际task文件revision，或v1/v2实际ledger revision与该task规范化SHA-256组成的legacy引用；不声称旧格式有任务级revision。`dependencies`保存账本显式依赖DAG的完整传递上游闭包；每项绑定其当时的`verification_revision`、实现SHA、基准摘要及直接依赖ID，不是代码依赖图。输入摘要将状态和值一起计算，确保缺字段、空数组和非空数组不同。`verification_basis`是可重算摘要的规范字段，摘要由title、change_ids、dependencies、implementation_commit及输入声明状态/值组成；required_tests是关联信息，不纳入摘要。摘要使用固定JSON编码及SHA-256。`test-record`从当时读取的权威Task Record及完整传递依赖闭包生成快照；调用方不得提交或替换快照。重复执行必须创建新test ID。

历史Test Record没有快照时保持原始内容，recover只将其适用性标为`UNKNOWN_NEEDS_REVIEW`；不得推导缺失revision/输入摘要。适用性判断固定顺序：快照/记录/契约字段不可读或缺少、未知测试契约版本、Git差异不可读、依赖无法读取 → `UNKNOWN_NEEDS_REVIEW`；已知不兼容契约版本、Test Record commit不等于snapshot source_commit、当前任务实现commit不同于快照source_commit、验证修订变化、已绑定依赖修订变化或快照模式命中路径 → `STALE`；输入状态为`NOT_DECLARED`或恢复侧派生为`UNKNOWN` → `UNKNOWN_NEEDS_REVIEW`；状态为`DECLARED_EMPTY`或`DECLARED`且以上均未命中 → `CURRENT`。因此将声明缩窄或改回旧值都不能复活旧PASS。空声明仍要求测试commit、任务实现commit和快照source_commit相符。失败及历史PASS的原始结果不改写。

该快照是确定性适用性元数据，不是密码学签名或测试执行的远程证明；它不改变项目授权或正式验收规则。

## 恢复与主Agent约定

适用性决策顺序：缺少声明（`NOT_DECLARED`）或来源未知（`UNKNOWN`）一律`UNKNOWN_NEEDS_REVIEW`，即使工作区无变化；无快照历史测试同样UNKNOWN。快照、证据、受支持测试契约版本、Git差异或依赖无法读取时UNKNOWN。测试commit与快照source commit不匹配、当前任务实现commit变化、verification revision变化、任一传递上游修订/实现/基准变化、依赖图变化或快照输入模式命中路径时`STALE`。只有声明状态为`DECLARED_EMPTY`或`DECLARED`且上述不确定/失效条件均未发生，才能为`CURRENT`。空声明与字段缺失不能合并；任何适用性判断都不改写原始PASS/FAIL。

check核对当前snapshot结构、引用、提交和证据；v1还校验整段旧history和保留关系。recover额外读取当前HEAD/工作区，不写入；输出任务阶段、任务验证状态、原始测试结果、证据适用性、checkpoint下一步和blockers。对每个已有implementation_commit的task，用git diff --name-only实现SHA→当前HEAD及工作区变动，与可选`verification_inputs`模式匹配；命中已声明输入则标`STALE`，未命中则为`CURRENT`，存在变化但缺少声明或Git差异不可读则为`UNKNOWN_NEEDS_REVIEW`。`allowed_paths`不参与此判定。元数据单独提交不自动作废有效证据；无checkpoint必须标明不能恢复，不假造下一步。recover的所有错误响应（含结构或读取错误2）都须显式ready_to_resume=false、revalidation_required=true。任何缺失/篡改证据或未解决stale/unknown均不应报告可直接继续；ready_to_resume仅表示记录/工作区一致，不构成执行授权。

任务可用可选`pull_requests`显式关联一个或多个GitHub PR；recover复用实时PR列表，并仅为关联PR读取一次提交SHA清单。输出逐任务诊断`PR_OPEN`、`PR_MERGED_TASK_NOT_DONE`、`PR_MERGED_NOT_IN_MAINLINE`、`PR_HEAD_MISMATCH`、`PR_STATE_UNKNOWN`或`PR_REFERENCE_INVALID`。合并状态、实现提交归属和目标主线集成分别核验；任何结论都不写回账本，也不自动把任务设为DONE或推导测试/正式验收通过。PR查询不可用、列表被截断或提交关系无法验证时保留UNKNOWN。

如果最新交接记录包含`origin/main` SHA，recover先验证提交对象和祖先关系，再读取该SHA到实时main的变更路径。确认记录SHA是当前main祖先后，按任务自身及显式依赖闭包中的`verification_inputs`评估：无命中为`MAINLINE_ADVANCED_UNRELATED`，命中为`MAINLINE_ADVANCED_AFFECTED`并要求针对性复核；输入未声明、脏工作区、Git对象/差异不可用时为`MAINLINE_IMPACT_UNKNOWN`；记录SHA不属于当前main祖先链为`MAINLINE_HISTORY_DIVERGED`。显式空输入仍与缺失声明不同；`allowed_paths`不参与判断。PR与主线诊断仅影响派生恢复结果，不改写历史测试PASS/FAIL或账本。

主Agent在接收需求变化、分工/接口变化、测试结束、实现提交、阻塞、交接和结束时更新记录。只在发生有意义进展时记录；先收集子Agent准确提交/命令/退出码/证据，再写账本，不能从“完成”自述推导PASS。更新需expected-revision，冲突后重读，不盲目覆盖。未提交实现不能写已验证DONE；先保存差异并保持IN_PROGRESS/BLOCKED，稳定实现提交后再关联测试。记录提交可后于实现提交，不要求证据自包含自身SHA。

沿用现有TASK/STATUS/WORKLOG/HANDOVER：填写变更/任务/测试/实现SHA与progress revision引用，不维护第二套自动状态机。账本是原生协调记录；若项目已有数据库正式状态权威，继续遵循它，不能以本记录冒充已领取或验收。已有project-sidecar引用变化仍按原规则报告，不能手改部署锁消除漂移。

边界：Unix本地合作文件锁，不宣称Windows、网络文件系统或断电事务保证。输入、v1历史和单文件大小有明确上限；超限应先保留归档再受控处理。检查不是可信安全审批或签名证明；`init`默认创建v3，显式`--schema-version 2`可创建v2，不会自动迁移任何已有项目账本。v2/v3不提供逐revision完整历史；任务与测试历史需按需从Git/PR/CI/项目证据恢复。身份索引只记录ID及初次摘要，不可替代对象；对象缺失会使检查返回结构错误。v3同一目录进程使用本地文件锁，不保证跨worktree、跨设备互斥，不提供远端CAS。项目必须保留重要未解决失败和当前有效证据引用。
