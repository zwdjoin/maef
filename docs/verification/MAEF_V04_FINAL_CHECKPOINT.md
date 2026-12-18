# MAEF V0.4 最终验收恢复检查点

检查时间：2026-12-18（Asia/Shanghai）

## Git 与 PR 状态

- 远端 `main`: `ab6d37d0c65e9a2d59e33f67d52361f43f073de5`
- PR #120: MERGED，merge commit `ab6d37d0c65e9a2d59e33f67d52361f43f073de5`，base `993d2adfc8bbc650abe25eb4f0358242bd8ffc6c`，head `5a8e1cb14a031691e6b4d3a42824a44323d81247`
- PR #118: OPEN / DRAFT，head `3dd382e13afd71a5cbf67687e9c4631be8d96975`；描述仍待更新以反映 #120 已合并及 backlog 中已交付/未完成分项。
- 修复分支 `fix/v04-codex-skill-discovery`: `94e3030b38599fa3ad023b537c2140e8b363d2e9`
- 初始候选 checkout 工作区干净；本轮在 main 快进到 merge SHA 后创建 `docs/v04-final-acceptance` 分支。

## 可复用证据

- PR #120 最终 head 的独立评审 PASS；base/contracts Python 3.11、3.12、3.13 六个 job 与 Docs CI 成功。main 合并后的 Python CI 与 Docs CI均成功。
- main wheel SHA-256: `d6546f54170b3485c9efbdc240a1643fb400860bbba8e60fefb7a3429a9b5942`; wheel 内容同步校验 PASS；隔离 venv CLI 两种版本查询均为 0.3.29。
- G1–G7 历史专项证据由 `MAEF_V04_IMPLEMENTATION.md`、`MAEF_V04_ACCEPTANCE.md`、`MAEF_V04_G1.md`、`MAEF_V04_G7_OFFLINE_REPRO.md` 及 V13 设计保留。本检查点不覆盖历史失败和 UNKNOWN。

## 本轮待办

1. 修复合成 benchmark 在 macOS 错报 `ru_maxrss` 单位；添加单元回归。
2. 更新版本到 0.3.30 与 Skill sync manifest。
3. 完成本轮验收矩阵、README/安装说明是否需要更新的影响判断。
4. 对最终 head 独立复评，运行必需 CI，更新 PR #118 与 #120 的记录（#120 已合入，不做重复更新）。
5. 不发布 0.4.0、不创建 tag、不修改 UIM/IMU 或全局配置。

## 环境限制

- Codex Desktop 来源选择、正文加载和规则执行没有宿主可核轨迹，保持 UNKNOWN；按已支持的仓库级 Skill 路径可先行使用，后续在提供加载状态证据的 Desktop 环境补验。
- Windows/Linux symlink checkout 未实机验证。
- macOS 无 `/proc/self/io`，物理 I/O 计数 UNKNOWN；不以 0 代替。
- 真正原生 Session 覆盖、实际模型身份/费用和跨模型用量仍 UNKNOWN，离线合成基准不替代真实验收。
