# MAEF Progress v1 revision 11 历史账本完整性调查

审计日期：2026-12-07（Asia/Shanghai）

## 结论摘要

**事实：** revision 11 的 JSON 结构和 SHA 格式有效。账本涉及 7 个不同 commit SHA；4 个在本次审计仓库对象库中存在，3 个不在。缺失的三个 SHA 都是实际提交：另一份本地仓库保留其 commit objects，GitHub API 可以解析其精确 SHA，远端分支当前也能到达这些对象。没有证据表明它们曾被 Git 清理。

**根因判断：** 账本在 PR #22 中随功能以 Squash 方式合入 main。PR 源 head 包含 928af9e、ccd649d、865e79a；Squash merge commit e06e8ff 的父提交只有基线 3e404f7，树中则包含引用这些 SHA 的 revision 11 账本。新 clone 从 main 取到账本，却不一定取得这三个非祖先提交对象。Progress 校验通过本地 `git cat-file` 判断提交对象是否存在，于是报 `INVALID`。这是本地对象库缺少账本引用的真实对象，不是格式错误，也不是足以证明历史记录虚构的证据。

**推荐：** 保持账本原文，未来从仍可访问的真实远端 ref 恢复三个对象并校验原 SHA（方案 B）。本轮未执行恢复。

## 审计基线

- 账本：`.maef/progress.json`，schema_version 1，revision 11，历史 11 项；文件 15,459 字节。
- 原始 SHA-256：`3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322`。审计前后相同。
- 审计仓库：`/workspace/work/maef-p1-records`，分支 `docs/record-p1-remediation`，HEAD `122e2e8643930a4ef56db07824f5dba3b5f42864`；该工作区干净，账本受 Git 跟踪。
- 当前远端 main：`6c2dfaf2e690a67771d367125181197f89a6e5c8`。
- 另检查 `/workspace/maef`：此工作区有用户暂存/修改内容，本调查未改动。

## revision 11 中的提交引用

扫描全部 11 个历史快照中的任务实现提交、测试提交和 checkpoint HEAD，共 7 个唯一 SHA、89 次出现（同一历史事实在多个 revision 重复记录）。

| SHA | 全历史引用次数 | 审计仓库对象状态 | 其他来源核验 |
|---|---:|---|---|
| `6cb4144dbec6d1731aa9ae7c920e53c8cf7c4e41` | 35 | 存在，commit；本地可达 | GitHub API 可解析 |
| `5727b66c24cbac02eeb8847b595915f12c5031d2` | 1 | 存在，commit；可达 | GitHub API 可解析 |
| `b95ce195d727c62048911727793842c11ea127fd` | 25 | 存在，commit；本地可达 | GitHub API 可解析 |
| `3e404f7613907db9b980e35a84310825c25609f6` | 3 | 存在，commit；可达 | GitHub API 可解析 |
| `928af9e0d602a676e9144b2241a1127ca0ca9d57` | 5 | 本仓库缺失 | 另一本地库存在；远端分支可达 |
| `ccd649d02f7fe59fbffa3f28f26d9aadb04c14ff` | 15 | 本仓库缺失 | 另一本地库存在；远端分支可达 |
| `865e79a51522a69b976938bd199e9157a1c3b56b` | 5 | 本仓库缺失 | 另一本地库存在；远端分支可达 |

缺失 SHA 的历史引用：

- `928af9e…`：revision 7–11 的 `TEST-MAEF-PHASE1-CONSUMER-NEUTRALITY`，共 5 次。
- `ccd649d…`：Phase 1/只读兼容任务与测试，以及 revisions 8–10 的 checkpoint，共 15 次。
- `865e79a…`：revision 11 两个任务、两项最终测试及 checkpoint，共 5 次。

SHA 均为完整、格式正确的 40 位十六进制值，GitHub 返回的 SHA 与账本一致。父链为 `3e404f7 → 928af9e → ccd649d → 865e79a`。

## Git 对象、历史与远端来源

**审计对象库：** 对全部 7 个 SHA 执行 `git cat-file -t`，4 个返回 `commit`，三个目标 SHA 不存在。仓库不是 shallow clone。审计仓库当前分支及其现存 refs 不包含三个目标对象。

**另一份本地对象库：** `/workspace/maef` 中三个 SHA 均可解析为 commit。`git fsck --full --no-reflogs --unreachable` 将它们列为 unreachable commits，reflog 也有对应提交记录；这表示对象仍存在但没有当前 ref 可达，并不代表已经被清理。

**GitHub：** 只读 API 对三个 SHA 均返回提交元数据。远端 `review/autonomous-development-loop` 分支当前可达它们；比较结果显示该分支分别以三个 SHA 为共同基线并在其后继续提交。未执行 fetch。

**PR #22：** [完善 MAEF 按项目选择协作能力与持续任务推进](https://github.com/zwdjoin/maef/pull/22) 已合并。GitHub 记录 base SHA `3e404f7613907db9b980e35a84310825c25609f6`，head SHA `7c3181a4cb6a9111a496e4063b052aa322340bd1`，merge commit `e06e8ff5f5b3e9959d2ed31274fa090a9f112286`。三个缺失 SHA 均为 PR head 的祖先。Squash merge commit 的父提交只有 `3e404f7`；它包含账本树更新，却没有保留三个原提交的祖先链。当前 main 包含 e06e8ff，但三个 SHA 不属于 main 祖先链。

**根因判断：** Squash merge 保存了关于原始提交的历史引用，却不保留被引用对象相对 main 的可达性。当前审计 clone 对账本引用对象不完整；并无证据表明账本 SHA 错误或对象已被全局清理。远端 ref 当前可访问，不保证未来永远保留。

## check 与 recover 实际行为

在审计基线运行只读命令：

- `PYTHONPATH=src python3 -m maef progress check --project .`：退出码 1，`status=INVALID`，revision 11；报告 8 条当前快照记录的 `commit object unavailable`，覆盖任务、测试和 checkpoint 对三个缺失 SHA 的引用。
- `PYTHONPATH=src python3 -m maef progress recover --project . --summary`：退出码 1，`status=NEEDS_REVALIDATION`，`revalidation_required=true`、`ready_to_resume=false`。列出同样的缺失对象，并明确说明没有查询实时 PR、无法发现其他设备状态，正式验收不会从提交或账本推断。

实现依据：

- `src/maef/progress.py:148–188` 解码 v1/v2/v3 并验证 v1 历史序列、快照形状及保留关系。
- `src/maef/progress.py:548–566` 对 SHA 执行本地 `git cat-file -t`，对象不可用就报 `commit object unavailable`。
- `src/maef/progress.py:1189–1222` 将校验问题映射为 `INVALID`。
- `src/maef/progress.py:2479–2495, 2523–2578` 执行只读恢复判断，并将未解决问题映射为 `NEEDS_REVALIDATION`。
- `docs/contracts/PROJECT_PROGRESS.md:11–12, 73, 79` 规定只读校验、缺失对象阻止 ready，迁移不将无效状态转成有效。

**一致性判断：** `INVALID` 符合当前本地对象存在性契约；`NEEDS_REVALIDATION` 与检查失败一致。二者分别表示账本/证据校验失败和当前不能安全恢复，不相互矛盾。它们不是测试被改成 FAIL，也不是正式验收失败。已观察到的限制是，校验把“此 checkout 暂无对象”与“对象无法从可信来源恢复”合并处理。

## 对任务及测试证据的影响

- 三个对象缺失影响 Phase 1 两项任务、相关测试及 checkpoint 的本地 SHA 验证；账本中原始阶段、测试结果和 artifact 摘要均未改写。
- 早期进度任务和引用复核任务的 SHA 在此对象库存在。但旧 Test Record 缺少执行快照，recover 仍将其适用性报为 `UNKNOWN_NEEDS_REVIEW`。这是独立的 legacy 证据限制。
- recover 对所有任务均阻止 `ready_to_resume`，并不表示所有历史任务实现都丢失或失败。
- 正式验收仍是 `UNKNOWN_NOT_INFERRED`，符合契约。

## v1/v2/v3 兼容性

- v1 保存完整 history；schema/历史关系可验证，但当前提交对象校验依赖本地对象库。
- v2 保存当前 snapshot，不自动迁移；迁移已有无效引用时按契约保留并报告 `INVALID_PRESERVED`。
- v3 将任务、测试拆分到独立文件；它本身不会恢复 v1 中引用的 Git 对象。
- init/check/recover 不会自动迁移。迁移不是修复对象缺失的替代方案，也不能把 `NEEDS_REVALIDATION` 转为 `VALID`。

## 恢复方案（不超过三种）

| 方案 | 充分性 | 风险 / 兼容性 | 用户批准 | 改变历史事实 |
|---|---|---|---|---|
| **A. 账本不变，只补外部证据**：记录 PR #22、head SHA、merge SHA、GitHub 提交链接和可达远端 ref | 足以证明对象真实；但本地 `cat-file` 仍失败 | 风险最低；check 状态不变，依赖远端记录可用 | 单纯审计记录无须改账本；若写入仓库文档按正常授权 | 否 |
| **B. 从可信来源恢复原 Git 对象（推荐）**：从当前仍可访问的远端 ref 获取精确对象，核对类型、SHA 和父链，再重跑 check/recover | 强：GitHub API、远端分支 ancestry 和另一份本地对象库相互印证 | 会写入本地对象库/可能改变 fetch refs；仅恢复精确对象，不改账本。recover 仍可能受旧快照 UNKNOWN 阻塞 | **需要单独授权**；本轮只读，不执行 | 否 |
| **C. 对象来源失效时制定显式账本迁移**：保留原始文件和摘要，追加可追溯解释，不替换旧 SHA/原始结果 | 需另有充分历史证据；当前无需采用 | 风险最高，影响 v1 历史语义和下游读取 | **需用户/维护者明确批准** | 新增解释记录；不得改写旧事实 |

### 推荐

优先 B，账本保持原样。将来在获准后仅从可验证的原始远端 ref 恢复三个 commit objects，逐项验证 SHA、类型、父链，再进行只读重检。若暂不恢复，可用 A 说明远端来源，但 `check` 仍应保持 `INVALID`。若远端对象今后不可获得，再评估 C，不删除证据或伪造替代 SHA。

## 未解决与未知

- 远端分支未来是否永久保留未知；不能证明所有设备、镜像或备份都保存对象。
- 本调查没有在审计仓库下载对象、核验提交树内全部 blob、修改 Git refs、恢复账本或重跑恢复后的校验。
- legacy 测试缺少执行快照造成的 `UNKNOWN_NEEDS_REVIEW`，需与本次三个 SHA 缺失分开处理。
- 未修改任何 Progress 文件、Git 引用/reflog 或 GitHub Issue；未迁移账本，未把任何状态转换为有效。
