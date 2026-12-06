# 验证证据快照修复验证记录

## 范围与基线

- 基线：MAEF 0.3.3，`cddf49d56004bd4a4a8d522dfbded2a3fc1361e0`。
- 功能分支：`codex/progress-evidence-snapshots`，worktree `/Users/zwd/.codex/worktrees/maef/progress-evidence-snapshots`。
- 版本候选：0.3.4。未修改 IMU/UIM 正式账本，未执行消费项目迁移、Tag 或 Release。
- 用户批准范围：ADR-STATE-004、任务验证输入状态、Test Record 不可变快照、恢复适用性及 v1/v2/v3 兼容验证。

## 实现及设计评审

- ADR-STATE-004 已完成并经独立设计评审；决策保留 `NOT_DECLARED`、`DECLARED_EMPTY`、`DECLARED`、恢复派生 `UNKNOWN` 的区别。历史 PASS 原样保留；旧证据缺快照时适用性为 `UNKNOWN_NEEDS_REVIEW`。
- 新 PASS/FAIL 记录由工具生成快照，包含执行提交、关联 task revision、`verification_revision`、输入状态和值及摘要、测试契约版本和显式依赖 DAG 的传递上游快照。复跑使用新 Test ID。
- 首轮独立代码评审发现传递依赖未传播，属于阻断。实现已改为记录传递闭包以及每个上游的直接依赖 ID；任意上游基准变化或依赖图变化使证据 `STALE`，并保留账本结构有效性。新增三层依赖变化及依赖图变化回归。最终 SHA 复评待完成。

## 已执行验证

| 验证 | 命令/方式 | 实际结果 |
|---|---|---|
| 定向输入状态、旧 PASS 不复活及恢复摘要 | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python3.11 -B -m unittest -v` 指定 9 项用例 | 9 passed，3.2 秒，退出码 0 |
| Progress 全套 | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python3.11 -B -m unittest -v test_progress` | 94 passed，35.515 秒，退出码 0 |
| 新增依赖传播 | 5 项指定依赖回归 | 5 passed，1.326 秒，退出码 0 |
| 13 个历史隔离探针 | 复制原探针到 `/private/tmp`，仅调整其源仓库和测试文件指向当前候选 worktree后运行 | 退出码 0；结果见下表。原探针文件未修改 |
| 独立设计评审 | 独立 Reviewer 检查 ADR commit `af788801248d7f005b9aec1cbf12f25da73a80cb` | 通过，可进入实现；最终实现评审另行执行 |

历史探针结果摘要：

| 场景 | 结果 |
|---|---|
| v3 声明且无变化 | CURRENT，check VALID，原始 PASS 保留；无 checkpoint，故不能恢复 |
| v1/v2/v3 缺少声明且无变化 | 全部 UNKNOWN_NEEDS_REVIEW，原始 PASS 保留，不能恢复 |
| v3 显式空声明 | 接受并作为 `DECLARED_EMPTY`；原探针预期 REJECTED 已被本轮批准语义取代 |
| v2 声明输入未变/变更 | 依次 CURRENT / STALE；原始 PASS 保留 |
| 无关文档变化 | CURRENT |
| 上游变化 | 上游 STALE；下游因依赖证据未解决而阻断 |
| 缺失 Git 对象 / Git diff 不可用 | UNKNOWN 或 INVALID，均未错误放行 |
| v2/v3 先使证据过期、再缩窄输入声明 | 当前任务声明显示 CURRENT，但原测试证据均仍 STALE；v2/v3 均 `ready_to_resume=false` |

## 首轮整仓测试失败及处理

1. 基础环境执行 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python3.11 -B -m unittest discover -s tests -v`，退出码 1：缺少可选 `PyYAML`，contract validation 和 traceability 测试不能导入。
2. 在 `/private/tmp/maef-evidence-snapshots-venv` 建立隔离 venv 后，初次尝试 `pip install -e '.[contracts]'` 退出码 1：worktree 不在允许的直接写入目录，setuptools 无法在源码目录写入 egg-info。没有生成仓库内产物。
3. 调整为仅在临时 venv 安装可选依赖并通过 `PYTHONPATH=src` 加载源码。补齐 pytest 并刷新 Skill 清单后，完整 `pytest -q tests` 为 297 passed、40 subtests passed、1 failed；唯一失败是新增 PROJECT_STATUS 行包含具体消费项目名，触发 `test_core_and_default_templates_are_consumer_neutral`。此为本轮引入的文档回归，已改成通用表述，待最终重跑。

修复后使用临时 venv 以 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ... -m pytest -q -p no:cacheprovider tests` 重跑：**298 passed、40 subtests passed，57.37 秒，退出码 0**。`-p no:cacheprovider` 仅关闭 pytest 文件缓存插件，未跳过测试。

## 尚未执行 / 待完成

- 最终独立代码评审及其发现修复。
- 最终全量测试、Skill 同步检查、wheel/源码外安装、CLI 验证及版本转换检查。
- 对最终提交 SHA 的 13 探针复验（若最终修改影响判定逻辑）。
- 版本更新后的 package 测试、PR、必需 CI、Merge Commit 集成及 main 祖先核验。
- 用户决策无需追加：实施范围由本轮用户指令明确授权；不自动迁移消费项目。

## 最终候选复评与扩展验证

独立代码复评绑定 `c6b4d71b18606876e629662cf3c2c9bae9a9d51e`，未发现阻断；复评者要求统一文档中“直接上游”与完整传递闭包的口径，并明确 `NOT_RUN` 不代表已执行。已修订 ADR 与契约：只有已执行的 PASS/FAIL 记录生成执行快照，依赖快照及适用性比较覆盖显式 DAG 的传递闭包。此次文档修订后，仍需对最终提交 SHA 再次独立复评。

最终候选的实际验证结果：

| 验证 | 命令/方式 | 实际结果 |
|---|---|---|
| 全部测试 | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /private/tmp/maef-evidence-snapshots-venv/bin/python -B -m pytest -q -p no:cacheprovider tests` | 298 passed，40 subtests passed，57.37秒，退出码0 |
| Skill 同步与版本转换 | `scripts/verify_skill_sync.py`；`scripts/verify_skill_sync.py --check-version-transition --base-ref origin/main --head-ref HEAD` | 均 PASS；0.3.3→0.3.4，版本/清单同步一致 |
| Skill/Plugin 回归 | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python3.11 -B -m unittest -q test_skill_sync test_skill_plugin_package` | 29 passed，5.197秒，退出码0 |
| AST 语法检查 | 对 `src/maef`、`tests` 的 Python 源文件执行无写入 AST parse | PASS；未创建 pycache |
| 包构建 | `scripts/package_skill_plugin.py --commit HEAD --output-dir /private/tmp/maef-evidence-distribution-c6b4d71` | Skill ZIP 与 Plugin ZIP 均成功，版本0.3.4；包摘要与源码提交记录见命令输出/临时产物 |
| wheel | 基于 `git archive HEAD` 的临时源码目录执行 `pip wheel --no-deps` | wheel `maef_core-0.3.4-py3-none-any.whl`；SHA-256 `568e81403f87b7e4bf763a8f589241bf7cd45ccacc3d5d6712f0ae5a075d2f6e` |
| wheel 资源及源码外 CLI | `verify_skill_sync.py --wheel <wheel>`；临时 venv 安装 wheel 后 `maef --version` | 资源检查 PASS；CLI 输出 `maef 0.3.4` |
| 环境校验 | 在临时安装环境执行 `verify_environment.py` | PASS：TOML、通用项目记录、会话捕获、SQLite integrity、feedback import；不包含消费项目/真实 runner 验证 |
| 分发诊断 | `scripts/verify_skill_sync.py --distribution-audit --package <plugin.zip> --package <skill.zip>` | 两包状态 BUILT、provenance SOURCE_COMMIT_VERIFIED、issues 为空；宿主安装/加载仍为 UNKNOWN |
| 空白及补丁检查 | `git diff --check origin/main...HEAD` | PASS |

首次全量测试的失败及原因已保留在上文：基础环境缺少可选依赖；临时环境首次全量测试暴露一条把消费项目名称写入通用状态文档的回归，已修正后全套通过。wheel 环境检查第一次因 `git archive` 不包含 `.git` 无法运行，随后仅在 `/private/tmp` 临时源码副本初始化 Git 元数据并验证通过；未改动仓库源码。最终文档修订不改变运行时代码，提交后应复核 diff、版本转换、全量测试及最终独立评审；PR CI 仍为交付门禁。

最终收尾复跑时，直接执行 `scripts/verify_skill_sync.py` 因脚本文件无可执行位退出 126；改用 `python3.11 scripts/verify_skill_sync.py` 后首次检查发现契约文档摘要已变化，manifest 刷新命令因 worktree 权限限制不能写回。按同一工具定义计算 `PROJECT_PROGRESS.md` SHA-256 并更新 `sync.json` 后，基础同步检查、0.3.3→0.3.4版本转换检查和 `git diff --check` 均 PASS。该清单修订后 Skill/Plugin ZIP 与 wheel 需用最终提交重新生成/检查；不得沿用先前提交生成的包作为最终候选产物。
