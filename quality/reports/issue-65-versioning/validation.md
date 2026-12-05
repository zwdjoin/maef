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
| `git diff --check` | 退出码 0 | 最后文件改动后需再次执行并填入最终结果。 |

## 修正的验证调用问题

- 第一次定向测试退出码 1：新增运行时版本一致性后，旧测试仍把配置/源码版本不一致当作普通摘要 FAIL；另一个多提交夹具错误地从首次升级基线验证普通 patch。已修正测试夹具，使版本不一致按校验错误拒绝，并以 0.2.0 为普通 patch 基线；随后两个定向套件均通过。未改低验收标准。
- 第一次示例测试调用漏传 CI 所需 `PYTHONPATH=examples/native_inventory`，退出码 1、导入失败。按 CI 原命令补环境后 15 项通过；这不是产品代码失败。
- 已在验证器中把旧的“当前运行时 0.1.0”历史描述改成“历史 Core 基线 0.1.0、当前包元数据版本 0.2.0”，避免版本升级后误报。

## 尚待完成

- [ ] 从最终提交构建 wheel，使用源码目录外的新虚拟环境安装；核对 `maef-core` 元数据、CLI、22 个契约资源、Skill 资源与 `verify_skill_sync.py --wheel`。
- [ ] 从最终提交运行 `scripts/package_skill_plugin.py`，检查插件与 Skill 包中的版本及来源元数据均为 0.2.0；仅生成本地临时产物，不发布。
- [ ] 完整门禁及最终 `git diff --check`。
- [ ] 精确 PR head 的独立评审和七项必需 CI。
- [ ] 以 Merge Commit 合入后核验原始 PR head 可达，更新本记录、项目状态/交接并关闭 Issue #65。

以上待完成项没有通过以前，不得将 Issue #65 标为完成。
