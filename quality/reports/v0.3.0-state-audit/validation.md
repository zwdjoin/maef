# v0.3.0 状态管理审计验证记录

## 固定基线与边界

- MAEF 审计分支：`codex/audit-v03-state-architecture`
- 基线：`main` / `origin/main` `e760a89e274a881ca820599bb57a066dc2cb0ce4`
- 审计运行时基线版本：`0.2.3`；PR #76 按后续用户授权更新为 `0.2.4`。
- 审计阶段未修改 MAEF runtime 或 Schema；用户随后授权 PR #76 将包补丁由 0.2.3 更新至 0.2.4。IMU 正式工作区未改。
- 真实 IMU 样本为完整隔离克隆，源账本/PR 证据的 SHA 与摘要见 `imu-r60-replay-summary.json`；无真实硬件测试。

## 实际执行命令及结果

| 命令/检查 | 退出码 | 实际结果 |
|---|---:|---|
| `/Users/zwd/work/project/maef/.venv/bin/python -m pytest -q tests/test_progress.py tests/test_maef.py` | 0 | 87 passed，10 subtests passed，32.50 秒。仅运行相关模块，不是全量维护测试；最终文档提交后再次执行，结果相同。 |
| `scripts/verify_skill_sync.py --refresh --review-note ...`；随后 `scripts/verify_skill_sync.py` | 0 | PASS；pyproject、运行时版本和同步清单一致，为 0.2.4。 |
| `tools/history/verify.py` | 0 | `PASS_ORIGINALS_AND_BOUNDARIES`；历史原件摘要和边界通过。 |
| `git diff --check`（审计文档落盘前及提交前） | 0 | 无空白错误。最终工作区检查退出 0。 |
| 必需文档 `test -s` 检查 + `.github/workflows/doc-check.yml` 三个必需文档检查 | 0 | 审计报告、实验报告、ADR、路线图及主架构/契约/路线图文件存在且非空。 |
| 原持久环境 `.venv/bin/python scripts/verify_environment.py` | 1 | 发现环境安装元数据为 `maef-core 0.2.2`，源码与项目元数据为 `0.2.3`。这是原有虚拟环境的陈旧安装，不是源码测试失败。 |
| `python -m pip install --no-deps -e ...`（原审计隔离环境）后运行 `scripts/verify_environment.py` | 0 | PASS；审计时源码与安装元数据均为 0.2.3。工具同时说明当前没有正式 JSON Schema validator，且未验证消费项目/真实 Runner。 |
| `pip wheel --no-deps .`；源码外 `verify_skill_sync.py --wheel <wheel>`；临时 venv 安装后从 `/private/tmp` 执行 `python -c ...` 和 `maef --version` | 0 | wheel 为 `maef_core-0.2.4-py3-none-any.whl`，SHA-256 `2895893a6136d44b0d9facd693e97c37a6c81fadcc5cbb5384239aa0b733af0d`；wheel Skill 校验 PASS，导入版本与 CLI 均输出 0.2.4。

### 隔离实验

在系统 Python 3.9.6、macOS 26.6.2 arm64 上执行：

```bash
python3 quality/reports/v0.3.0-state-audit/bench_storage.py \
  --output quality/reports/v0.3.0-state-audit/bench-results.json \
  --tasks 10 50 100 1000 --workers 1 4 8 \
  --ops-per-worker 60 --repeats 3
python3 quality/reports/v0.3.0-state-audit/crashcheck.py
python3 quality/reports/v0.3.0-state-audit/git-boundary.py
```

- 存储实验 72 组配置、216 次重复；期望更新数全部保留，lost updates 为 0。结果在 `bench-results.json`。
- 故障与 fencing 探针 15 项通过，包括 JSON/SQLite 提交边界中断、过期 token 拒写及两进程竞争接管。竞争使用共享 start Event 同步启动，结果在 `crash-results.json`。这是本机适配器模型，不覆盖外部副作用、断电或异地设备。
- Git 边界探针确认全局账本的不同任务字段并行修改会冲突；分任务文件的不同任务可干净合并；两个工作树内 SQLite 文件相互隔离；临时裸仓库对同一 ref 的竞争推送拒绝非快进。结果在 `git-boundary-results.json`，不是 GitHub API/规则实测。
- 真实账本重放在完整隔离 clone：`progress check` 为 `VALID` / exit 0；`progress recover` 为 `NEEDS_REVALIDATION` / exit 1。归档与重放的关键状态和分类匹配；119 条原始测试记录均为 PASS，115 条适用性为 stale。未把历史结果冒充为本轮产品测试。

## 实验夹具失败与处理

- shell 中 `python` 不存在，退出 127；改用 `python3`。
- 系统 Python 编译缓存默认路径不可写；改用临时 `PYTHONPYCACHEPREFIX`。
- SQLite 首轮夹具错误关闭了 worker 复用连接，导致 `sqlite3.ProgrammingError`；修复实验脚本后重跑全矩阵。
- 首轮 Git worktree 夹具复用了已 checkout 分支/错误共同基线，Git 拒绝操作；调整到唯一 worktree 分支及共同基线后重跑。
- 上述为验证夹具/本机环境问题，不是 MAEF runtime 缺陷；修订前失败证据均保留于本轮执行记录，没有计入通过数。

## 未执行及门禁状态

- 未运行完整 `pytest`，因为未改运行代码；相关 progress/task 与版本同步套件已运行，最终 PR CI 应运行项目要求的完整检查。
- 未执行真实 IMU 硬件、真正两台设备、GitHub CAS、分支保护或网络文件系统验证。
- 初次 draft PR #76 head `fb71e57caedad912ee985c4cbcb9dfef8e71e01d` 的版本检查失败，原因 base/head 均为 0.2.3，base Python 3.11/3.13 被矩阵 fail-fast 取消；该历史失败已由用户随后授权版本补丁递增解决。后续用户授权后提交 0.2.4 版本变更，`verify_skill_sync.py --check-version-transition --base-ref origin/main --head-ref HEAD` 对 `9b9085bee509b816440bf0710d2de54fe943ec84` 返回 PASS/0，base 0.2.3、head 0.2.4，恰好递增一个 patch。该 SHA 的 PR CI 尚以 GitHub 实时记录为准。
- 仓库版本策略要求有文件变更的 PR 按规则递增 patch；用户已在 PR #76 评论中授权本 PR 从 0.2.3 升至 0.2.4，且转换检查已实际通过。该补丁仅用于本 PR 合规集成，不构成 v0.3.0 发布或标签授权。

## 本轮记录解释

这是审计文档和隔离实验的交付，不是 v0.3.0 实施、生产批准、迁移授权或 IMU 验收。`ADR-STATE-003` 保持 `PROPOSED`，待用户决定。

## S0 状态语义解耦验证（2026-12-06）

- 实施提交：`eb7986be0af4a0b2fa06bf2e250ac93381f0cab9`，分支 `codex/feature/v03-state-semantics`，目标基线 `3d0a56bbb3f0f519ce46c24d270deab24f194f35`，MAEF版本0.2.5。
- 定向回归：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_progress.py tests/test_maef.py`，退出码0，92 passed、14 subtests passed（35.82秒）。覆盖任务阶段与失败/未运行测试分离、SHA匹配与证据适用性分离、`allowed_paths`与验证输入分离、legacy缺少输入时未知、summary完整性和只读边界。
- Skill/契约同步：`.venv/bin/python scripts/verify_skill_sync.py` 退出0；`git diff --check` 退出0。
- 版本转换：`.venv/bin/python scripts/verify_skill_sync.py --check-version-transition --base-ref origin/main --head-ref HEAD` 退出0；0.2.4→0.2.5，恰好递增一个补丁版本。
- Wheel：`pip wheel --no-deps --no-build-isolation .` 实际构建 `maef_core-0.2.5-py3-none-any.whl`，SHA-256 `03798e87bf02c3d15deb1123052fed1cf8d1db8f0f4fd91bc5d23b6e8f7a7709`。源码外 `verify_skill_sync.py --wheel` 通过；Python 3.11.17隔离环境安装后 `python -m maef --version` 输出`maef 0.2.5`。
- 环境尝试记录：首次使用系统默认Python 3.9.6安装wheel，退出码1（包要求Python≥3.11）；改用已存在的Python 3.11.17后安装和验证通过。首次直接执行非可执行的同步脚本退出126，改用`.venv/bin/python scripts/verify_skill_sync.py`后运行；代码/契约变更期间一次同步检查因清单摘要尚未刷新退出1，最终显式刷新清单并复查通过。上述是验证命令/环境修正，不是产品测试失败，也没有跳过检查。
- 真实账本只读重放：使用已有完整临时克隆`/private/tmp/imu-v03-r60-full`（源提交`2b5a9565c94c3ecb8050c09bd13491825f1929ad`，revision 60，账本SHA-256 `b527c716e93cd0f163d4bfd62f38f11a636260cc3899433560658a0fd1005485`），通过已安装的0.2.5 wheel执行：

  ```bash
  python -m maef progress check --project /private/tmp/imu-v03-r60-full
  python -m maef progress recover --project /private/tmp/imu-v03-r60-full --summary
  ```

  第一条退出0 / `VALID`；第二条退出1 / `NEEDS_REVALIDATION`。24项任务中23项为`UNKNOWN_NEEDS_REVIEW`、1项未开始。119条历史测试记录原始结果全为PASS、没有失败；恢复将79条标为STALE、40条标为UNKNOWN，未把未知项目自动放行。源账本摘要前后一致，Git工作区前后均干净。没有执行IMU产品测试或正式验收；产品验收仍为`UNKNOWN_NOT_INFERRED`。聚合结果及SHA见 `s0-semantics-r60.json`。
- 解释限制：旧记录没有`verification_inputs`时，系统不能据`allowed_paths`猜测影响；相关变更全部保持未知。故此次分类不代表119条证据已重新适用，也不减少后续定向核验义务。摘要中的115条基线过期数来自此前0.2.3审计重放，本轮只读复用其结果，没有重跑基线。
- 独立评审（首轮head `1c87f58065b3aa12017a24d2c3496398812c1468`）：未发现代码阻断项，指出工具不能证明显式`verification_inputs`声明完整。评审建议明确任务设计者/项目评审核实声明覆盖批准需求、接口与验收输入；来源或完整性未核实时，不应依赖`CURRENT`放行。已在进度契约和Skill中加入此信任边界。因后续文档提交会改变PR head，最终head需由Reviewer确认该增量且CI重新验证。

## S1 任务级状态与局部恢复（2026-12-06）

- 授权依据：Issue #73 最新交接评论 `https://github.com/zwdjoin/maef/issues/73#issuecomment-7449819774`，授权在S0后继续任务级JSON/局部恢复；保留 v1/v2 兼容和显式迁移/回退；不新增SQLite权威、不实现远端CAS、不自动迁移消费项目。`ADR-STATE-003`仍为`PROPOSED`。
- 实施分支：`codex/feature/v03-task-local-state`，基于最新 `main` `c10bdfbcad528c29e8ac869a1afb340ed6652531`。核心实现提交 `57fa1d2373e4d168d8b375811adec65701a18c5f`，后续依次提交下游依赖修复 `d31996a495207b9d5a72b7db47af7156b174483c` 和Skill资源摘要 `d722f728417d66085d7503e35e8c9110a99b2273`；当前实现/包内容提交为d722，版本0.2.6。本节及项目状态在最终文档提交中更新。
- 结构：显式 schema v3 的项目文件只保留项目级变更/检查点；任务各自以JSON和revision保存，测试事实按ID create-only 保存；小型身份索引用于发现删除、遗漏及两步创建中断。读取结果仍投影为既有恢复视图。`progress init`默认仍用v2；v1/v2到v3必须显式迁移。迁移先精确备份、按摘要重试生成文件、迁移清单先于最后的项目指针切换；回退要求原备份、revision、清单及所有迁移文件未变。此流程不是多文件原子事务。
- 定向命令：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_progress.py tests/test_maef.py`，退出码0，106 passed、14 subtests passed，38.81秒。
- 完整命令在下游依赖修复、Skill摘要提交后重跑：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests`，退出码0，276 passed、41 subtests passed，57.43秒。覆盖v1/v2兼容投影、显式迁移、内容等价/精确回滚、迁移与对象创建中断、已删除/无索引记录检测、幂等重试、同任务revision竞争（单一成功）、不同任务并发更新、不可变测试及任务级恢复/依赖阻塞。
- `.venv/bin/python scripts/verify_skill_sync.py`退出0，0.2.6同步PASS；版本策略命令 `.venv/bin/python scripts/verify_skill_sync.py --check-version-transition --base-ref c10bdfbcad528c29e8ac869a1afb340ed6652531 --head-ref HEAD`退出0，主线0.2.5→本提交0.2.6，变更PR恰好递增一个patch。
- Wheel基于最终实现/Skill提交d722构建：`.venv/bin/python -m pip wheel --no-deps --no-build-isolation --wheel-dir /private/tmp/maef-s1-wheel-final .`退出0；产物`maef_core-0.2.6-py3-none-any.whl` SHA-256 `efbb6cc1e4d3bc2b01fb958882354398313185332de5a241de5fe4b3bd599928`。安装到源码目录外`/private/tmp/maef-s1-installed-final`后，在`/private/tmp`执行`python -m maef --version`输出`maef 0.2.6`，`python -m maef progress --help`列出新旧命令；`/Users/zwd/work/project/maef/.venv/bin/python /Users/zwd/work/project/maef/scripts/verify_skill_sync.py --wheel /private/tmp/maef-s1-wheel-final/maef_core-0.2.6-py3-none-any.whl`退出0。Pip只报告本机缓存目录不可写并禁用缓存，构建/安装成功。
- Skill分发包基于d722：`.venv/bin/python scripts/package_skill_plugin.py --root . --commit HEAD --output-dir /private/tmp/maef-s1-skill-package-final`退出0。插件ZIP SHA-256 `ea95ac6e46736b7b15019ff6e66335de60e66df6134bd28628f266ebebfa4358`；Skill ZIP SHA-256 `3987ce5db41402fe0048013be514b009f859a8a6ac8dbb3fd0dd7eeefae13dd1`；包内MAEF版本0.2.6、源码提交与同步摘要均绑定d722。
- `git diff --check`退出0；`python -m py_compile src/maef/progress.py src/maef/cli.py tests/test_progress.py`退出0。Skill sync资源完整性检查通过。wheel包含`maef/progress.py`；Skill独立打包，不内嵌于Python wheel（与既有分发结构一致）。
- 失败及处理：最初实现阶段一项迁移文件数断言仍只计两个目录，加入任务/测试身份索引后失败；修正预期为四类生成文件后通过。下游依赖修复后，全量测试曾因插件包测试只读取Git提交快照而发现同步manifest仍对应旧源码；刷新`sync.json`后，再次运行时manifest刷新尚未提交，提交快照检查仍失败。将manifest作为同一PR提交后，打包专项测试通过，全量回归276/41通过。期间一次源码外wheel组合命令在切换至`/private/tmp`后使用相对脚本路径退出2；改用脚本绝对路径后wheel校验PASS。未删测试、未跳过门禁。
- 独立评审：针对 `d31996a495207b9d5a72b7db47af7156b174483c` 的只读增量复核发现并促成修复下游依赖闭包缺失；最终复核结论为“已修复、无新增阻断”。评审确认反向依赖闭包包含传递依赖，DONE子任务能阻止上游降级，失败不写入且账本仍VALID。非阻断建议：任务图极深时当前逐轮扫描全任务可能增加开销；若真实规模增长再以反向邻接表队列遍历优化。该审查未声称为GitHub账户审批。
- 最终评审总评绑定 `26abcd526fd63f76370ba66efaa188729be040e0`：独立Reviewer确认之后只有同步清单/验证/交接文档变化，不影响代码评审；结论无阻断。该评审结论已在PR评论保存。
- GitHub交付：单一PR [#78](https://github.com/zwdjoin/maef/pull/78) 已推送并保持开放，目标`main`；初始head为`26abcd526fd63f76370ba66efaa188729be040e0`。该head的base Python 3.11/3.12/3.13、contracts 3.12/3.13及Docs已成功，contracts 3.11仍运行。随后状态文件变化会形成新head，必须重新核对其七项必需检查。Issue #73仍开放，未合并。
- 待验收：PR最新head的GitHub七项必需检查及集成尚未完成。真实多设备/网络文件系统、断电事务、真实消费项目账本迁移和业务验收均未测试/未执行；本机flock只保护同一工作树 `.maef` 目录内的短写入临界区，不保证跨worktree/设备互斥。没有真实远端CAS。

## S2 最终验证与验收准备（2026-12-06）

### 固定事实

- 开始时核验 `main`、`origin/main` 均为 `0ff7d32db5df30b4cd7bdcf7f8a604d56140df23`，工作区干净，运行时 `maef 0.2.6`。PR #78 已以 Merge Commit 合入；其原始 head `a3a7f81bc4fa846c5535681f01bfdf59e77f584d` 为合并提交第二父提交。Issue #73 仍开放、`status:proposed`；ADR-STATE-003 仍为 `PROPOSED`。本轮不批准 ADR、不迁移正式 IMU、不发布0.3.0。
- IMU 正式仓库仅只读核对：`/Users/zwd/work/project/imu-analyzer` 的 HEAD `f78dfccd5df9f410ac6946e021374a6e2fda25a6`，账本 schema v1/revision 8，SHA-256 `a9958e723fd6093fb9f71d8ac5dcfcba4b93d029dd82cb6ff2404da282ee38bc`。实验使用既有完整隔离 revision 60 克隆 `/private/tmp/imu-v03-r60-full` 的新副本，源提交 `2b5a9565c94c3ecb8050c09bd13491825f1929ad`；源账本3,012,507字节、SHA-256 `b527c716e93cd0f163d4bfd62f38f11a636260cc3899433560658a0fd1005485`，revision 60，4个需求、24个任务、119条测试记录。正式仓库和既有克隆前后摘要不变。

### 简洁验收矩阵

| 验收目标 | 实际场景与结果 | 结论 | 阻止架构验收 |
|---|---|---|---|
| 状态语义、测试事实与正式验收分离 | 真实账本 `check` 为 `VALID`/0；`recover` 为 `NEEDS_REVALIDATION`/1；临时项目完成全部任务后仍显示 acceptance `NOT_ASSESSED` | PASS | 否 |
| 原始测试事实不可改写 | revision 60 的119条测试在迁移前后逐ID、逐值相同；v3 create-only 和历史失败替代规则由全量测试覆盖 | PASS | 否 |
| 真实 v1→v3 迁移等价 | 官方 CLI 迁移，生成286个文件；迁移前后 `check` 均为VALID，完整 `recover` 的任务阶段、任务恢复、119条证据、stale/unknown/fail、阻塞与正式验收字段完全相同 | PASS | 否 |
| 精确回退与错误恢复 | 正常回退恢复源账本原始字节及SHA；在最终切换前注入中断后v1仍权威，官方CLI同revision重试成功 | PASS | 否 |
| 迁移安全负例 | 修改迁移文件、清单、迁移后任务分别导致回退拒绝且项目清单不变；缺失任务对象、测试对象、任务索引、测试索引均由 `check` 报ERROR/2；不匹配的已生成目标使迁移重试拒绝覆盖 | PASS | 否 |
| 独立任务并发与 Git 集成 | 两名原生子Agent在独立worktree分别实现A/B、运行测试、写独立revision；A/B合并干净，两个任务均为CURRENT | PASS | 否 |
| 同任务竞争 | 两个CLI进程用相同revision同时更新TASK-B：一项成功、一项退出2并提示重读；revision仅增加一次。两个worktree分别修改同一任务记录时，Git显示内容冲突，未静默合并 | PASS | 否 |
| 依赖一致性和局部阻塞 | A未完成时C转READY退出2、`dependency not done`；A完成后C继续并通过测试。之后仅更改A验证输入：A stale、依赖它的C局部未决，独立B/D保持CURRENT且LOCAL_EVIDENCE_CLEAR | PASS | 否 |
| 局部中断及独立会话恢复 | TASK-D真实部分实现时保存IN_PROGRESS/checkpoint；新Agent在无聊天上下文的新进程中读取recover并完成代码、测试和状态回写；恢复识别未提交文件。此为新Agent进程，不是桌面宿主重启 | PASS（限独立Agent进程） | 否 |
| 交接记录不误使测试过期 | 只改HANDOVER并提交后，A/B/C/D仍CURRENT；只改alpha验证输入后按上行结果精确失效 | PASS | 否 |
| v1/v2兼容及默认值 | 全量回归覆盖旧版本读取/迁移；显式CLI probe确认未给 `--schema-version` 时新建schema v2 | PASS | 否 |
| 实际规模性能 | 10/50/100任务CLI读取、摘要恢复；1/2/4/8进程对不同任务并发写入，所有12种配置最终 `check` VALID；100节点/99条边依赖链实测 | PASS（本机样本） | 否 |
| 必需质量门禁 | 本地全量测试、版本同步、wheel及Skill包；PR所需CI和独立最终评审尚待本PR执行 | NOT_RUN（远端门禁） | 是，集成前必须满足 |
| 跨设备、远端CAS、真实硬件及正式消费项目迁移 | 本轮未实施、未接触正式IMU状态 | OUT_OF_SCOPE | 否（非本轮验收条件） |

### 真实 IMU revision 60 迁移明细

- 迁移前命令：`.venv/bin/maef progress check --project ROOT`（0.419秒/0，VALID）；`... progress recover --project ROOT`（0.810秒/1，NEEDS_REVALIDATION）；`... progress recover --project ROOT --summary`（0.698秒/1）。恢复分类为79条stale测试、40条unknown测试、46条unresolved测试、23个unknown任务、`ready_to_resume=false`。这些是证据适用性/未知状态，不是119条测试失败。
- 迁移命令：`.venv/bin/maef progress migrate --project ROOT --to 3 --expected-revision 60`，退出0，`MIGRATED`、`source_state_status=VALID`、`generated_files=286`。备份SHA与源字节完全相同。迁移后check 0/VALID；完整recover与迁移前关键字段、测试事实对象逐项相同；recover仍exit1、NEEDS_REVALIDATION，79/40/46/23分类不变。
- 正常回退：`.venv/bin/maef progress rollback --project ROOT`，0/`ROLLED_BACK`；恢复后账本字节3,012,507，SHA仍为 `b527c716…1005485`。
- 中断负例：对官方迁移API仅在隔离克隆注入“最终替换项目清单前”一次 `os.replace` 故障，源清单保持v1/revision60及同一SHA；已写的备份/清单和24个任务文件保持。之后官方CLI迁移重试0/MIGRATED，check 0/VALID。伪造/删除负例分别输出 `Migrated file changed; rollback refused`、`Migration manifest digest mismatch`；修改任务后的回退也拒绝且不改当前清单。缺失任务、测试对象或索引时均exit2、`ready_to_resume=false`、`revalidation_required=true`。不匹配目标迁移重试退出2，仍保持源v1和原SHA。

### 多 Agent、并发与恢复

- 最小项目完全位于 `/private/tmp`。A实现 `alpha(value)=value*2`：代码提交 `8cc444d4602ec7a53815d8cfcbd3f90affe8b13d`，测试和记录提交 `b27194eb283d77120f23430edd85610bf5727e72`；B实现 `beta(value)=value+10`：代码提交 `73653c357549b213c37f2b3f1b25483aa2012453`，记录提交 `a27e1d25859f1eb47569fd7e033f420dd63cf698`。两名Codex子Agent分别持有worktree，测试原始输出保存在各自 `quality/test-*.log`。A/B独立状态文件在Git合并后无冲突。
- C依赖A，先尝试READY被拒；A已DONE后C实际实现摘要函数，命令 `python3 -m unittest tests/test_report.py` 退出0，代码提交 `dba0b62dc4e9cddae5f013674e876ca06232d4ca`。D在同一fixture中真实中断于IN_PROGRESS/revision3（部分实现提交 `e6e93c5346efcfc4e33ce0d841546e7637552cfa`）；新上下文Agent读取 `progress recover --summary` 后补完实现，`python -m unittest tests.test_resume` 退出0，提交 `7491cd24f7fbff1b818ffc056c28ebf948fd16e5`，日志SHA-256 `fb184ea57734512b1f088f9181209901b9cd46df3eb7eaa2500ea9e48dde20b5`。最终check 0/VALID、execution COMPLETE、recover 0/RECOVERED，四项任务的局部证据均CURRENT；正式acceptance仍NOT_ASSESSED。
- 同task竞争实际使用两个并发CLI子进程、expected revision=2：一项写入revision3成功，另一项退出2 `Task revision conflict; reread task file before retrying`；额外过期重试前后任务文件SHA均为 `94ebbbac…a0410b`，内容未变。两个worktree以相同revision修改同一TASK-B记录时，第二次Git merge产生明确CONFLICT；abort后check仍VALID。
- 研发夹具记录了环境/脚本问题：A/B首次测试日志目录不存在时shell重定向失败，测试进程未启动；A/B首次test-record因worktree不保留空的 `test-index/`、`test-runs/`目录而被CLI拒绝。后者是本轮复现的MAEF可用性缺陷，已按下节修复；前者是夹具目录准备问题。一次性能脚本错误地在同一4-worker组重复安排任务ID，服务正确拒绝陈旧revision；修正为不同任务后重跑通过。

### 性能与维护成本（macOS 26.6.2 arm64，Python 3.11.17，10 logical CPUs）

| 任务数 | v3状态文件数/字节 | `check` 中位/样本p95秒 | `recover --summary` 中位/样本p95秒 |
|---:|---:|---:|---:|
| 10 | 21 / 6,496 | 0.0568 / 0.1013 | 0.1771 / 0.1869 |
| 50 | 101 / 31,376 | 0.0491 / 0.0590 | 0.1704 / 0.1908 |
| 100 | 201 / 62,677 | 0.0533 / 0.0745 | 0.1789 / 0.2266 |

每个读操作重复3次，表中p95为最近秩样本，样本数仅3。12种任务数/并发数CLI写入配置各重复3轮，全部通过且每个任务revision各自递增；墙钟中位数约0.045–0.122秒。100节点、99条依赖链：CLI setup 4.92秒，check 0.053秒，recover summary 0.188秒；未观察到当前目标规模的明显深依赖瓶颈。fixture恢复exit1是因为有意让任务保持PLANNED/无验证证据，不是命令错误。1000任务压力测试未执行。本机结果不代表跨设备性能。

每个fixture任务声明2条 `verification_inputs` glob；在相同任务文件序列化中，字段带来的数据增量为每任务58–59字节（100任务共5,890字节）。主要成本是任务设计者维护约1–2条直接输入模式并在接口/验收变化时复核；它不是自动依赖发现或完整性认证。不要为此构建全量源码依赖图。

### 本轮缺陷及修复

首次在新Git worktree写入第一条v3测试记录时，Git未保存原仓库中的空 `test-index/` 和 `test-runs/` 目录，`test-record`退出2。新增的窄修复只在两目录均不存在、且 `git ls-files` 确认无已跟踪测试记录时重建空目录；仅缺一侧、Git读取失败或已有已跟踪记录缺失时继续拒绝。两项回归分别验证新worktree首次记录成功、已跟踪记录目录删除后拒绝且文件树不变。未更改数据schema、迁移格式或默认版本。

- 定向：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_progress.py tests/test_maef.py`，退出0，109 passed、14 subtests（36.77秒）。
- 全量：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests`，退出0，278 passed、41 subtests（53.15秒）。Skill sync检查退出0、框架版本0.2.7。最终提交 `a60fa6c504ecee2dc1dd16ddca69a7b90589201c` 对应 wheel `maef_core-0.2.7-py3-none-any.whl` SHA-256 `4f4bd08b790fe1b674cca695078845ff99379dbf067495436a9ef8ddae92649f`；wheel 内资源摘要校验通过。使用 Python 3.11.17 venv 在源码目录外安装该 wheel，`python -m maef --version` 输出 `maef 0.2.7`，`python -m maef progress --help` 保留全部 progress 命令。系统Python3.9.6安装因要求Python≥3.11而被拒，是环境版本不满足。
- Skill插件绑定提交 `a60fa6c504ecee2dc1dd16ddca69a7b90589201c` 打包通过：同步清单SHA-256 `712640483c68b9d4b1f44f67856d3b133e52d850f1c184e23210540a6721eb49`；插件ZIP SHA-256 `b02270ffe70bb5a2456474cd87b4ee9faf8f0cabdae42c3d687e738ead138d49`；Skill ZIP SHA-256 `c5f61256ab046ba6e45229f0838240c076a3012b82246fecb457a25d4cd0ca3f`。版本转换检查确认相对 `origin/main` 从0.2.6仅递增一个patch到0.2.7。
- 最终非作者技术评审、PR head七项CI和合并后CI仍待执行。MAEF仍为开发补丁版0.2.7，不升0.3.0、不打tag、不发布。

### 验收建议（不是批准）

建议用户有条件接受ADR-STATE-003的S0/S1窄范围：状态语义分离、任务级本地JSON、独立revision、局部恢复、显式迁移/保护回退、以Git完成跨worktree集成。远端CAS、跨设备同任务独占、消费项目自动迁移仍明确不支持。暂不建议把v3设为新项目默认：虽然100任务本机探针正常，但缺少消费项目所有者对v3迁移和持续使用的正式验收；继续让v2作为默认，v3保持显式opt-in。由于ADR仍PROPOSED、PR评审/CI待完成、未进行正式消费项目迁移，本轮尚不具备宣布v0.3.0或生产批准的条件。

## 最终批准与 v0.3.0 交付补充（2026-12-06）

以下记录取代本报告早期“ADR仍待批、v2保持默认”的审计快照结论；历史实验数值和已完成验证继续有效。用户最终决策来源为 [Issue #73 comment 7451420533](https://github.com/zwdjoin/maef/issues/73#issuecomment-7451420533)。批准范围是状态语义分离、任务级JSON/独立revision、局部恢复、显式迁移及保护回退、本地文件锁与Git跨worktree交接；明确不含远端CAS、跨设备严格互斥、正式消费项目迁移、tag/Release。

- 新项目默认格式：`src/maef/progress.py` API `initialize()` 默认值和 `maef progress init` CLI 默认均改为 schema v3；`--schema-version 2`仍显式可用。已有账本仍因“已存在拒绝覆盖”而保持原字节和 schema，不自动迁移。
- 架构记录：ADR-STATE-003按批准范围修订为 `APPROVED`，包含准确批准来源及未纳入范围；实施计划、README、项目进度契约、Skill指引和版本规则同步。
- 版本门禁：框架从0.2.7升级至0.3.0。`verify_skill_sync.py`仅增加精确 `0.2.7→0.3.0` 一次性授权转换（Issue #73 comment 7451420533）；既有 `0.1.0→0.2.0`例外及后续每PR恰增一个patch规则保留。测试覆盖获批转换通过和之后未经授权的minor转换失败。
- 兼容性回归：API和真实CLI临时Git项目分别验证默认v3、显式v2、对已存在v2账本再次init失败且账本字节不变。既有全量套件仍验证v1/v2读取、显式迁移和受保护回退。
- 本地验证：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_progress.py tests/test_skill_sync.py`，102 passed、21 subtests（含首次夹具缺少Git仓库初始化的失败；修复夹具后重跑通过）。完整测试：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q tests`，281 passed、41 subtests。最终代码提交的测试和远端门禁状态须按Issue/PR实时结果继续补记。
- Wheel：`.venv/bin/python -m pip wheel --no-deps --no-build-isolation --wheel-dir /private/tmp/maef-v030-delivery/wheels .`退出0；源码外 `verify_skill_sync.py --wheel`退出0；wheel SHA-256 `ee98fcc6ded33bc1454e5e0a0cace4bc2abaf4adac9c0c82820e8f726983c696`。Python 3.11.17隔离venv从源码目录外安装成功，`python -m maef --version`输出`maef 0.3.0`；实际CLI初始化临时项目分别生成schema 3（省略选项）和schema 2（显式选项）。
- 约束：版本0.3.0为本次MAEF框架元数据和wheel版本；没有创建Git标签/GitHub Release，没有写入正式IMU项目，也未新增SQLite状态权威或远端CAS。跨设备互斥、消费项目正式验收仍未验证/未执行。
