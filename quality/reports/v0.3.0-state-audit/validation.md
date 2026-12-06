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
