# Issue #60：账本读取基线与摘要输出验证

日期：2026-12-05  
测量基线：MAEF main `0657ca77dec973e3c08b3a55f796fdde02eda157`，PR #62 的 Merge Commit。实现提交：`b41e04aacd0c7a1c2dc5b44ec4b5d389d35230ef`、`e7a1a7f23d1488999ec5afdade21ec04c800c077`。
范围：只读检查 MAEF 自身 `.maef/progress.json`，优化恢复结果的初始读取；不改账本 Schema、内容、历史 SHA 或消费项目。

## 基线事实

| 指标 | 实测 | 说明 |
|---|---:|---|
| 账本文件 | 79,739 bytes、2,144 行 | SHA-256 `3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322` |
| 账本修订 | 11 | 最新快照含 3 changes、4 tasks、9 tests |
| 紧凑 JSON 快照累计长度 | 48,988 bytes | 所有历史快照序列化长度之和 |
| 最新紧凑快照长度 | 7,387 bytes | 累计/最新为 6.63 倍；仅为当前 11 个修订的观测，不据此外推生产增长 |
| 完全相同的实体记录重复 | 83 / 108 次实体出现（76.9%） | 按 ID 和紧凑 JSON 完全相同计算；对应 30,670 / 42,591 紧凑实体字节（72.0%） |
| Git 克隆深度 | 非 shallow | 仍有账本引用的历史对象缺失，因此不是浅克隆造成 |

本地对象库中 `6cb4144`、`b95ce19` 可用；`865e79a`、`928af9e`、`ccd649d` 不可用。它们涉及多个任务、测试和 checkpoint，所以一次缺对象会在校验中产生 8 条引用错误。复用 #57 已记录的历史核验：该情形是账本 SHA 指向未进入当前对象库的旧提交，不是账本格式错误，也不能说明历史提交不存在于 GitHub。此次不重复远端全量查询、不写入历史或取得新对象。

## 恢复命令基线

在相同 main 基线、无代码修改的初始测量中，执行三次：

| 命令 | 退出码 | 结果 | 中位耗时 | 输出 |
|---|---:|---|---:|---:|
| `.venv/bin/maef progress check --project .` | 1 | `INVALID`，8 条 commit object unavailable；execution `COMPLETE`，formal acceptance `NOT_ASSESSED` | 87.19 ms | 935 bytes，SHA-256 `a498733044e5f2330e83b6d4357761a2663a890a82cc10dea89b2e0d425996c8` |
| `.venv/bin/maef progress recover --project .` | 1 | `NEEDS_REVALIDATION`，`ready_to_resume=false`；正式验收 `UNKNOWN_NOT_INFERRED` | 1,441.50 ms | 48,937 bytes，SHA-256 `dfba65440a92b586d33084c4b9e30ed829e76f6a566a2a6a24576709173dfb70` |

命令没有运行账本中记载的测试，没有改账本。对象缺失和保留的历史 FAIL 都不能被摘要输出隐藏或提升为通过。

## 本轮最小改进

新增可选 `maef progress recover --project ROOT --summary`。它仍执行现有完整恢复检查和 Git 关系核对，再只呈现初次恢复所需的任务/测试状态、证据引用、失效项、错误、工作区、可见主线/远端摘要、检查点和验收未知状态；省略明细列在 `omitted_detail_sections`。默认完整输出保持原样。初次恢复由 Skill 推荐摘要模式，遇到冲突再读取完整输出和具体来源。

不加速底层账本解析或 Git 扫描，不变更 `progress.record`、Schema、文件历史或恢复状态判定。摘要优化的是 Agent 首轮读取量，不宣称 CLI 执行时间下降。

同一代码工作树下各运行三次，结果如下：

| 命令 | 退出码 / 状态 | 中位耗时 | 输出字节 | 输出 SHA-256 |
|---|---|---:|---:|---|
| `PYTHONPATH=src .venv/bin/python -m maef progress recover --project .` | 1 / `NEEDS_REVALIDATION` | 2,143.83 ms | 51,205 | `0956cac7acee8d5481fc3882ecffdc6962af851a4dfebc296f7a7c83c811cf10` |
| 同上并加 `--summary` | 1 / `NEEDS_REVALIDATION` | 1,758.35 ms | 20,804 | `91ccd54bf973938de528c6f20d73873354fc3a80e6b8a900c3759706b39f00a5` |

两种输出的退出码及状态、修订、HEAD、检查点、任务阶段、测试结果/证据引用、过期任务、问题、账本状态、正式验收、恢复就绪与下一步字段完全一致。摘要输出少 30,401 bytes（59.4%）。三次耗时样本受本机和工作区状态影响，不作为速度承诺。精确 Token 数无法获得，标记未知。

账本运行前后 SHA-256、文件大小和 mtime 完全相同：`3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322` / `79,739 bytes` / `1796448030168634047 ns`。

## 失败与修复记录

- 首次完整进度测试新增摘要用例时，48 项中 1 项失败：无交接的 fixture 返回 `handover.latest=None`，摘要投影直接遍历后触发 `TypeError`。已调整为兼容无交接值。
- 实际 MAEF 账本的 `handover.latest` 是映射对象，而不是列表；第一次直接运行暴露摘要又把映射键当对象的错误。已按映射/列表/空值分别安全处理，并在单测中增加有当前交接记录的真实 CLI 场景。
- 首次同步 Skill 时摘要实现还未提交，插件打包器按规则拒绝从未提交工作树打包。提交 `b41e04aacd0c7a1c2dc5b44ec4b5d389d35230ef` 后重新打包成功；该拒绝保留为来源保护证据，不计作成功验证。

没有跳过测试、删除历史失败或更改验收阈值。

## 本轮测试证据

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `.venv/bin/python -m unittest discover -s tests -p test_progress.py -v` | 0 | 49 项通过，25.512 秒；包含摘要与完整恢复字段一致性、只读边界、退出码保留、交接映射及 PR head/CI 状态保留场景 |
| `.venv/bin/python scripts/verify_skill_sync.py --refresh --review-note 'Issue #60：新增 progress recover --summary，保留完整检查语义并优先按需读取细节'` | 0 | 显式同步 Skill 来源及清单 |
| `.venv/bin/python scripts/verify_skill_sync.py` | 0 | PASS |
| `.venv/bin/python -m unittest discover -s tests -p test_skill_sync.py -v` | 0 | 11 项通过，0.639 秒 |
| `git diff --check` | 0 | 通过 |
| 外部临时 venv 中构建并安装 wheel 后执行 `maef progress recover --project <MAEF> --summary` | 1（预期业务状态码） | CLI 输出可解析 JSON；状态 `NEEDS_REVALIDATION`、8 条历史对象问题、`ready_to_resume=false`；包内命令正确保留实际失败，不误报成功 |

源码目录外 wheel 构建命令：`.venv/bin/python -m pip wheel --no-deps --no-build-isolation . -w /private/tmp/maef-issue60-final-64py_zeu/dist`，退出码 0。`maef_core-0.1.0-py3-none-any.whl` 大小 140,368 bytes，SHA-256 `36357ad2eecfd4400514b8f6131655b7b357c057704ca206db62a1a7f7941862`。另建临时 venv 安装后从源码目录外调用 CLI；JSON 解析和返回码一致性断言通过。原 MAEF 账本当前是 `NEEDS_REVALIDATION`，所以该只读命令按约定返回业务状态码 1，不是安装错误。

固定提交的 Skill 插件包验证：`.venv/bin/python scripts/package_skill_plugin.py --output-dir /private/tmp/maef-issue60-skill-e7a1` 退出码 0；打包识别 MAEF `0.1.0` 和实现提交 `e7a1a7f23d1488999ec5afdade21ec04c800c077`。插件包 SHA-256 `7c8d2b6df49840a5e0026869640750601555f00b0b9ff99f7263f8e4a499e80e`，Skill ZIP SHA-256 `352a0b876f68232395144409e2af192a93276355053086abe0108b04426edc9b`。这些是临时构建产物，不提交到 Git。

## 最小方案评估与限制

当前绝对文件大小约 80 KB，不足以仅凭 11 个修订授权或证明需要迁移；实体层面确有重复快照，但应先验证摘要模式是否改善会话恢复，再以更长的真实账本和隔离合成序列测写入、验证和恢复成本。

建议保持 v1 账本只追加、不改写；当前仅使用摘要作为 Agent 初次读取入口，细节按需读取。未来若真实数据表明文件/校验成本达到项目可接受阈值，再单独评审“当前快照 + 追加增量 + 有界 checkpoint”与 Git 历史方案。若涉及 v2 Schema、迁移、历史内容改写或回滚策略，必须先提交明确方案及等价性验证计划，等待用户决定；本轮没有实施。

**Issue #60 不能据此关闭。** 该 Issue 的长期增量/迁移验收仍未完成；当前只完成其获授权的基线、摘要读取能力及最小方案评估。
