# MAEF V0.4 实施记录

实施入口：[总体设计](../architecture/MAEF_V04_DESIGN.md)，[验收方案](../verification/MAEF_V04_ACCEPTANCE.md)，[G1 现状审计](MAEF_V04_G1.md)。本文件记录 `develop/v0.4-optimization` 的实际实施、测试、评审和后续恢复入口。只记录已发生事实；候选功能、CI、评审和正式验收分别判断。

## 授权与基线

- 用户已授权按 Astra 设计在 MAEF 长期优化分支连续实施获批范围。主线合并、消费项目升级、正式发布、#70/G7 新采集工具和未经另批的 #111 产品修复明确排除。
- 设计提交：`53e0338e5c067d221ea7a4b4ff15bcdc10c26f35`。分支：`develop/v0.4-optimization`。起点 main `993d2adfc8bbc650abe25eb4f0358242bd8ffc6c`。本记录创建时该分支无其他 worktree，工作区在本批改动前干净。
- 执行环境：Linux，Python 3.12.14，Codex CLI 0.172.0-alpha.2。MAEF 专属虚拟环境 `/tmp/maef-v04-venv` 安装本仓库 `.[contracts]` 与 pytest。本地 CLI 原 PATH 未安装 MAEF，通过 `PYTHONPATH=src` 及该虚拟环境从当前仓库源码测试。没有安装 Skill 到全局宿主、改消费项目或使用真实项目数据。

## B1 · #117 检查点合并 SHA 反查

### 需求与改动

来源为 V4-06、G4、S11 与 #117。原问题是检查点 SHA 等于唯一已合并 PR 的 merge commit，且无当前任务和文本 PR 引用时，恢复器报告 `NO_EXPLICIT_PR_REFERENCE_FOR_CHECKPOINT`。

`src/maef/progress.py` 只在 `--remote`、PR 查询成功、检查点 SHA 格式有效且没有有效显式 PR 引用时，复用已有 commit→PR 查询。查询不触网写入项目 Git 对象；只读 metadata 与主线对象。候选 PR 必须由检查点 SHA 的查询结果关联，PR 历史可读，仓库查询一致，PR 状态为 MERGED、目标为 main，GitHub merge SHA 与检查点完全相同，且 merge commit 可验证为当前 main 祖先。多个候选、查询失败、无匹配、错误 base 或 merge 不在 main 时均保留 UNKNOWN。PR merge commit 不虚报为 PR commit history 的提交，不推导任务或验收状态。

远端反查复用现有请求计数，跳过空候选请求。获取缺失 PR head 对象仍通过现有临时对象存储，检查点内容不会写回账本或创建 Git 引用。

### 验证事实

- 新增回归覆盖无显式 PR 引用、唯一真实 merge SHA、多个 PR 关联、错误目标分支及 merge 不在 main。端到端用例验证查询输入 SHA、只读账本/HEAD/refs。另保留“没有反查仍 UNKNOWN”断言。
- 精确恢复回归五项通过。完整 `test_progress` 共 147 项通过，用时 45.5 秒。
- 安装声明依赖后的完整 `pytest -q tests`：366 passed，65 subtests passed，用时 59.49 秒，Python 3.12.14。该轮覆盖评审后的实时 mainline 顺序修正及旧本地 main 反例。
- `python -B scripts/verify_skill_sync.py` 刷新前因 framework_version 更新报告 runtime_files 不匹配。按现有工具要求用变更说明执行显式 refresh 后通过。刷新只更新源 Skill 摘要及 0.3.29 版本标记。
- 本批期间分别对版本和恢复源码变更做了两次有说明的 sync refresh；最终源检查和 wheel 清单检查均 PASS。构建 wheel `maef_core-0.3.29-py3-none-any.whl`，在 `/tmp/maef-v04-wheel-venv` 安装后从 `/tmp` 仓外加载，`maef.__file__` 指向该隔离环境的 `site-packages`，`maef --version` 为 0.3.29。
- 完整测试第一次在未安装测试依赖的原生环境运行 261 项，并因缺少 `rfc3339-validator` 和 pytest 有 3 个加载错误。这不是测试通过记录。之后安装 `.[contracts]` 和 pytest 并全量重跑成功。
- 独立评审无阻断问题，并发现本地旧 `main` 可能掩盖实时远端 main 不可达。已将自动发现路径收紧为仅使用本次远端查询返回的 main SHA 判断可达性，增加旧本地 main 仍可达而实时 main 不可达的反例。针对性回归 6 项通过。
- commit 后 `--check-version-transition`、Python 3.11/3.13 CI 及远端 PR/Actions 尚未完成。完整测试不等于 MAEF 正式验收，也不授权合并。

## B2 · 旧版 project-sidecar 锁引用复核

来源为 G6/S04/S14 兼容性与回退验证、#111。旧锁仍受部署检查器支持，但引用复核原先按当前四条默认引用读取，与历史锁中的九条集合不一致，导致规划、执行或恢复可能因缺少五个键而失败。

`src/maef/reference_review.py` 现在在规划时使用锁自身登记的引用路径；恢复时使用经过结构及摘要校验的计划引用集合。未登记的其他引用变化仍阻断，写入仍限于用户选定路径的锁元数据。新增测试覆盖旧锁规划、应用、已完成恢复、回滚、锁写入后 journal 完成前中断，以及恢复后逐字节保护旧版项目文件。独立评审确认路径和写集正确，并建议增加中断测试，已补测通过。初次历史复现的具体部署锁及原始项目工作区无法取回，本次以 MAEF 自有确定性夹具覆盖，不冒充真实消费项目复验。

## B3 · 阶段授权技术决策边界

来源为 G2/#119。`skills/maef-native-development/references/requirements.md` 增加普通技术自主决策、授权内受控契约/路径调整、重大决策三层规则，并区分推荐路径和硬授权边界。要求调整记录原契约、授权依据、必要性、兼容影响和验证，不允许从总体目标自行推导新写权。复用原授权、需求记录、规则同步和授权测试入口，没有添加状态、服务或新的审批步骤。

本次静态检查验证 Skill 摘要同步，`test_skill_sync` 25 项通过。跨模型实际行为验证尚未完成，文字修改不证明所有宿主已经加载新规则或执行效果已达标。

## B2/B3 共同验证

MAEF 最终完整 `pytest -q tests`：Python 3.12.14 为 368 passed、65 subtests passed（61.30 秒）；系统 Python 3.13 为 368 passed、65 subtests passed（59.69 秒）。3.13 的 `venv`/`pip` 不可用，测试只将 pytest 和 rfc3339-validator 安装到 `/tmp` 隔离目标，复用系统已有 PyYAML/jsonschema，没有改系统 Python。Python 3.11 未安装。B2 两个 legacy 专项用例均通过。最终 wheel 源码同步检查通过，安装到 `/tmp/maef-v04-final-venv` 后从 `/tmp` 仓外加载，`maef.__file__` 指向隔离虚拟环境的 `site-packages`，版本 `0.3.29`；wheel SHA256 `a59bf5b34b9a68882a2b7773fad510bee6cdf7417dec1df28955d4706883a855`。所有批次沿用 0.3.29，对相对 main 的 PR 保持唯一一次补丁递增。

## 恢复入口

从该分支的最新实际 HEAD 恢复，先检查 `git status -sb`、refs 和 worktree，读取本文件、设计中“原始需求与实施索引”及“第三阶段 G4”，只重跑被新提交或评审改变的证据。B1 通过之后，选择 G2/G3 中依赖已满足且能在 MAEF 隔离环境验证的连续交付任务；G7、真实消费项目试用、模型未提供环境及未另批工作保持排除或待验证状态。每完成一项实际改动，追加一条简短记录并链接精确提交和命令结果。
