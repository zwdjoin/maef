# Issue #60 / #64：账本收敛与恢复证据判定

## 范围与授权

- 基线：GitHub `main` 与本地 `main` 均为 `35e2940bb276bcc53edfc6f0c6927bd53bc4d021`；开发分支 `codex/feature/60-64-current-state-ledger`。
- GitHub Issue #60 和 #64 最新授权评论 `issuecomment-7436460897` / `issuecomment-7436461674` 覆盖同一批次：v2只存当前研发状态；兼容读取v1；允许显式备份迁移与受保护回退；旧测试只有经当前有效PASS替代后才解除阻塞；不自动迁移消费项目。
- 没有改 MAEF 正式 `.maef/progress.json`，没有改 IMU/UIM 或其他消费项目。

## 修改前复现和性能基线

基线源码由独立临时克隆固定在上述 SHA；真实 MAEF 账本仅在临时副本上验证。

| 项目 | 实测结果 |
|---|---|
| MAEF 真实账本 | schema v1，revision 11，79,739 bytes，SHA-256 `3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322`；紧凑快照累计 48,988 bytes，最新快照 7,387 bytes，重复快照比例 6.632 倍 |
| 真实旧状态 | `progress check`: `INVALID`/1，8项历史Git对象不可用；`recover`: `NEEDS_REVALIDATION`/1。后续迁移没有将这些错误清除 |
| v1合成80次记录 | 最终账本 137,200 bytes；总写入墙钟约1.794秒；首写约27.4ms、末10次均值约23.9ms |
| Issue #64隔离复现 | `status=NEEDS_REVALIDATION`、`stale_tasks=[]`、`stale_tests=["TEST-1"]`、`ready_to_resume=false`；TEST-1 PASS在旧提交，TEST-2 PASS匹配当前实现。旧测试错误地继续阻断恢复 |

合成基准每次写入的是相同大小状态，反映完整快照历史重复保存；它不代表所有真实项目的增长速率。

## 实现行为

- 新 `progress init` 创建 schema v2：`schema_version/project_id/revision/snapshot/last_note/migration_backup_sha256`，一个当前快照；记录时只原子替换当前快照并增加revision。v2不保留每次revision的完整快照，也没有新增数据库、事件表或调度服务。
- 旧v1仍可check/recover和按旧语义追加记录。`progress migrate --to 2 --expected-revision N`为显式转换；迁移前原始字节写入 `.maef/progress.v1.backup.json`，备份SHA绑定到v2。格式变化不自动变更 check/recover 的问题、授权或验收结论。
- `progress rollback`仅在原始备份SHA正确且 revision、project_id、当前snapshot及最后说明仍与迁移时相同才还原精确v1原件；迁移后新增或修改状态会拒绝回退，防止丢失新状态。迁移在备份后中断时，v1主文件仍可读，匹配备份可供安全重试。
- test_evidence以`task.required_tests`辨别当前要求；当前所需失败、未运行/不匹配实现，或任务路径已过期时仍阻断。未被当前任务要求的旧证据，仅当其所有关联任务都有对应当前实现的有效PASS时才标为`SUPERSEDED`，并继续报告原result、commit、artifact和`superseded_by`。没有当前替代的过期/失败记录显示`HISTORICAL_UNRESOLVED`并继续阻断；一个共享测试只要仍被任一任务要求，就不能被替代状态掩盖。完整恢复和`--summary`均输出同一判定。

## 修改后隔离验证

真实账本副本从基线克隆创建，修改前后以同一当前代码检查，确保比较只覆盖存储格式变换：

- 迁移结果：`status=MIGRATED`、`source_state_status=INVALID_PRESERVED`，保留同样8条缺对象问题；迁移前后 `check.status/exit_code/issues`一致。
- `recover` 的状态、退出码、revision、checkpoint、任务阶段、测试结果/证据状态、stale列表、问题、恢复就绪和正式验收字段逐项一致。
- 隔离回退：`status=ROLLED_BACK`；恢复文件与原始v1字节完全一致，SHA仍为 `3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322`。真实仓库账本SHA、大小、mtime未被修改。
- 相同合成80次当前状态记录的v2文件从第1次约1,524 bytes增至第80次约1,525 bytes；写入总耗时约1.657秒。该样本比v1合成最终文件小约98.9%，时间差较小且可能受运行噪声影响，不作为速度承诺。

## 命令及当前验证状态

| 命令/活动 | 结果 |
|---|---|
| `git fetch origin main` | 沙箱拒绝写 `.git/FETCH_HEAD`；未重试写入。GitHub commits API 核实远端main与本地SHA一致 |
| `.venv/bin/python scripts/verify_skill_sync.py --refresh --review-note 'Issue #60/#64：progress v2只保存当前快照，保留v1读取与显式备份迁移/安全回退规则；旧测试替代证据不覆盖当前失败门禁。'` | 退出0，刷新同步清单 |
| `.venv/bin/python -m unittest discover -s tests -p test_progress.py -v` | 最终61项通过，33.212秒，覆盖v1兼容、v2单快照、显式迁移/精确回退、备份篡改/新状态保护、迁移替换中断、共享测试与旧证据替代 |
| `.venv/bin/python -m unittest discover -s tests -p test_skill_sync.py -v` | 16项通过，1.849秒；包含版本转换及Skill同步规则 |
| `.venv/bin/python scripts/verify_skill_sync.py` | 退出0，PASS；MAEF版本0.2.2 |
| `.venv/bin/python -m pip install --no-build-isolation --no-deps -e .`；`.venv/bin/maef --version` | 安装成功；输出`maef 0.2.2`。pip缓存目录不可写提示导致缓存禁用，不影响安装 |
| `.venv/bin/python scripts/verify_environment.py` | 退出0，PASS；提示当前没有正式JSON Schema validator，且未做消费项目/真实Runner验证 |
| `git diff --check` | 退出0 |
| `.venv/bin/python scripts/verify_skill_sync.py --check-version-transition --base-ref 35e2940bb276bcc53edfc6f0c6927bd53bc4d021 --head-ref 43ffa070` | 退出0，确认本PR相对基线只增加一个patch版本：0.2.1→0.2.2 |
| `.venv/bin/python scripts/package_skill_plugin.py --output-dir /tmp/maef-issue60-64-skill-package` | 退出0；Skill插件包构建成功，包元数据包含MAEF 0.2.2、实现提交及同步摘要 |
| `.venv/bin/python -m pip wheel --no-deps --no-build-isolation . -w /tmp/maef-issue60-64-wheel` | 退出0；生成`maef_core-0.2.2-py3-none-any.whl`，142,595 bytes，SHA-256 `b95b6c0765f2254e398456abf8c9715d14b619df6c9127ed062ff5d06fdd973c` |

不运行本地无关全量套件。PR #69 已创建，基线为 `35e2940bb276bcc53edfc6f0c6927bd53bc4d021`。初始head `15485ef42dec76357346c698685068bb5c6e5559` 的六个Python矩阵检查（base/contracts × Python 3.11/3.12/3.13）及 `document-contract` 全部成功；独立只读评审无阻断，评审范围和精确SHA见PR评论。由于本次将上述信息补入状态文档，会产生后续head；合并前需对最终head重新确认七项CI并做文档增量复评。PR Merge Commit和Issue关闭状态尚未发生，不据此宣称完成。

## 效率记录

- 首个可靠时钟点为`10:44:19 UTC`；截至本次打包及版本验证完成的可计时区间约15分55秒，之前的上下文恢复和基线测量未做精确计时，最终交付总时间待PR交付后补齐。
- 实际遇到的错误：首轮恢复套件中摘要投影漏了新增状态字段，合成增长断言起初拿空账本大小作为比较基线；随后一轮有一段迁移等价断言放入错误测试方法；均为测试/契约整理，不是运行时数据缺陷，均已修复并重测。Skill同步检查曾因首次refresh后继续编辑进度契约/实现而发现清单摘要陈旧；核对差异仅为预期修改的两条文件，重新refresh后默认检查PASS。首次本地Git fetch被沙箱阻止写Git元数据，改用GitHub只读提交查询确认远端SHA，没有重复远端全量查询。
- Token统计：当前工具无法读取，未知。用户额外介入：本批明确授权为0次后续追加确认。
