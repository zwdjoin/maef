# Issue #65：MAEF 0.2.0 与 PR 补丁递增验证

## 范围与基线

- 仓库：`zwdjoin/maef`；任务分支：`codex/feature/65-version-0.2.0`。
- 起始主线：`e751651a04d605f6e12414f5458009298c85892e`；起始工作区干净。
- Python：本地项目虚拟环境 Python 3.11.17。
- 授权：Issue #65。此次允许 0.1.0→0.2.0；此后文件变更 PR 在同一 PR 中 patch +1，PR 内多次提交只计一次。无 Tag/软件包发布授权。

## 实际验证记录

| 命令/操作 | 结果 | 说明 |
|---|---|---|
| `./.venv/bin/python -m unittest discover -s tests -p test_skill_sync.py -v` | 15 项通过，退出码 0 | 覆盖版本一致性、获批初始升级、连续两个 patch PR、多提交只加一次、漏升/多升拒绝、空差异以及 CLI SHA 输出。 |
| `./.venv/bin/python -m unittest discover -s tests -p test_skill_plugin_package.py -v` | 4 项通过，退出码 0 | 覆盖 Skill 包输入、版本来源一致、来源摘要及拒绝篡改/覆盖。 |
| `./.venv/bin/python -m pytest -q tests` | 243 passed，37 subtests passed，退出码 0，46.74 秒 | 当前维护测试全量；本轮最后一次完整执行。 |
| `./.venv/bin/python tools/history/verify.py` | `PASS_ORIGINALS_AND_BOUNDARIES`，退出码 0 | 389 个历史成员、248 个物理文件、141 个别名；输出历史 Core 0.1.0 基线与当前包元数据 0.2.0。未启用历史运行时。 |
| `./.venv/bin/python tests/fixtures/contract_validation/verify_reference.py --source historical/originals/core-p2.5/maef_core_p2_5/contracts --output /private/tmp/maef-issue65-reference-results` | 26 项原始回归通过，退出码 0 | 隔离临时副本，未改历史原件。 |
| `PYTHONPATH=examples/native_inventory ./.venv/bin/python -m unittest discover -s examples/native_inventory/tests -v` | 15 项通过，退出码 0 | 原生多 Agent 示例验收。 |
| `./.venv/bin/python -m pip install --no-build-isolation --no-deps -e .` | 安装成功，退出码 0 | 修复本机既有 editable 元数据仍为 0.1.0、运行时代码已为 0.2.0 的环境漂移；没有改依赖。 |
| `./.venv/bin/python -c 'import importlib.metadata, maef; ...'` 与 `./.venv/bin/maef --version` | 包元数据、`maef.__version__`、CLI 均为 0.2.0 | 具体结果：`metadata 0.2.0`、`runtime 0.2.0`、`maef 0.2.0`。 |
| `./.venv/bin/python scripts/verify_environment.py` | PASS，退出码 0 | 现在同时断言 pyproject、运行时及已安装分发元数据一致。 |
| `./.venv/bin/python scripts/verify_skill_sync.py --refresh --review-note 'Issue #65…'`；随后不带参数校验 | REFRESHED / PASS，退出码均为 0 | Skill 清单框架版本为 0.2.0；默认校验无差异。 |
| `./.venv/bin/python scripts/verify_skill_sync.py --check-version-transition --base-ref e751651a04d605f6e12414f5458009298c85892e --head-ref 44e0a4181a300ff25e97f44b5ba756e51d9352a5` | PASS，退出码 0 | 实际解析并记录 base/head SHA；0.1.0→0.2.0 作为 #65 获批的一次性首升。 |
| `./.venv/bin/python -m pip wheel --no-deps --no-build-isolation . --wheel-dir /private/tmp/maef-issue65.itJ72o/wheels` | wheel 构建成功，退出码 0 | 产物 `maef_core-0.2.0-py3-none-any.whl`，SHA-256 `0b0e8d593a68198f3444985447bdefcc050e38481e901f604a13735b2ecee09d`。 |
| `./.venv/bin/python scripts/verify_skill_sync.py --wheel <wheel>` | PASS，退出码 0 | wheel 中 Skill 资源与同步清单逐项匹配。 |
| 临时新环境安装 wheel 后执行 `verify_distribution.py --mode wheel`（cwd 在源码目录外，`PYTHONPATH=''`） | `PASS_WHEEL_OUTSIDE_SOURCE`，退出码 0 | wheel 内分发元数据/runtime 版本相同；22 个 Schema、7 个模板资源齐全；CLI 与契约验证均运行成功。CLI 输出 `maef 0.2.0`。 |
| `scripts/package_skill_plugin.py --commit 44e0a4181a300ff25e97f44b5ba756e51d9352a5 --output-dir /private/tmp/maef-issue65.itJ72o/plugin` | 插件和 Skill 包生成成功，退出码 0 | MAEF/Skill 版本均为 0.2.0；来源提交为该 commit；插件版本包含 commit 与清单摘要。Skill zip 含 9 个文件。产物仅留在临时目录，没有发布。 |
| 对 wheel 与 Skill zip 作独立元数据读取 | 22 个 wheel Schema；Skill 清单与 `MAEF_VERSION.json` 均为 0.2.0 | 插件 `plugin.json`、来源文件、wheel 元数据、运行时与 CLI 版本相符。 |
| `git diff --check` | 退出码 0 | 初始代码提交前及验证结果文档更新后均执行通过。 |
| `gh pr checks 67` | 7/7 必需检查通过 | 结果绑定 PR head `42e83e703e09783ebbd8434e9a327a5363057b19`：base 3.11/3.12/3.13，contracts 3.11/3.12/3.13，document-contract。CI 日志实际显示版本转换任务 PASS，识别 #65 授权的首次升版。 |
| `gh api repos/zwdjoin/maef/branches/main/protection/required_status_checks` | 退出码 0 | 核实严格保护的七项上下文与上述必需检查一致；本轮未改仓库保护。 |
| PR #67 独立技术评审评论 | 无阻断意见 | Codex 原生非作者 Reviewer 对 SHA `42e83e703e09783ebbd8434e9a327a5363057b19` 评审；结论与边界已记录在 [PR #67](https://github.com/zwdjoin/maef/pull/67#issuecomment-7435647094)。该评论不是 GitHub 账户正式 Approve。 |

## 修正的验证调用问题

- 第一次定向测试退出码 1：新增运行时版本一致性后，旧测试仍把配置/源码版本不一致当作普通摘要 FAIL；另一个多提交夹具错误地从首次升级基线验证普通 patch。已修正测试夹具，使版本不一致按校验错误拒绝，并以 0.2.0 为普通 patch 基线；随后两个定向套件均通过。未改低验收标准。
- 第一次示例测试调用漏传 CI 所需 `PYTHONPATH=examples/native_inventory`，退出码 1、导入失败。按 CI 原命令补环境后 15 项通过；这不是产品代码失败。
- 第一次 wheel 安装探针在 zsh 命令中错误拼接 wheel extras，临时环境没有安装 `maef-core`，分发探针退出码 1。改为明确的 `"${WHEEL_FILE}[contracts]"` 后重新安装，并从源码目录外验证通过。之后一次独立 Schema 计数命令的绝对路径多了 `./`，退出码 127；改正后确认 22 个资源。构建本身、wheel 同步验证及最终分发探针均通过。
- 已在验证器中把旧的“当前运行时 0.1.0”历史描述改成“历史 Core 基线 0.1.0、当前包元数据版本 0.2.0”，避免版本升级后误报。

## 交付检查点

- [x] 已构建 wheel 并在源码目录外安装验证；具体来源 commit 为 `44e0a4181a300ff25e97f44b5ba756e51d9352a5`。
- [x] 已从同一提交生成插件与 Skill 包并核对版本/来源元数据；仅为临时验证产物。
- [x] 验证结果文档更新后 `git diff --check` 退出码 0。
- [ ] 评审检查点时 PR #67 尚未合入。合入前必须核验最新 head 的检查和评审；完成后按 GitHub 上的 PR #67 合并记录确认 Merge Commit、原 PR head 可达并关闭 Issue #65。PR 实时状态优先于此检查点。

此处保留的是评审检查点事实；它本身不代表正式版本发布或生产批准。
