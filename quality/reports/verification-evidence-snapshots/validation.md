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
