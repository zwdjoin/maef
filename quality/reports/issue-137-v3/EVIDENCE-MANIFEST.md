# Issue #137 V3 证据清单

## 本轮实际核对

| 证据 | 结果 |
|---|---|
| 当前分支/HEAD | `work` / `4435091ec635757809a06946f61f5ccc23648fea`，`git rev-parse HEAD` |
| 远端 main | `4435091ec635757809a06946f61f5ccc23648fea`，`git ls-remote origin refs/heads/main` |
| Issue #137 | GitHub `gh issue view 137 --repo zwdjoin/maef`：OPEN，正文 PROPOSED，更新时间 2026-12-23T04:13:41Z |
| 原 Issue 快照 | 与当前 Issue 正文 `diff -u` 无差异，SHA-256 `45d90be884a80a9208321092905362e16c18190fefe6e2290f2d6b5eb514b3fb` |
| V3 差异 | `diff -u v3-original-issue-snapshot.md v3-revised-design.md` 与 `v3-revision.diff` 经 `cmp` 一致 |
| MAEF 版本/Skill 同步 | `pyproject.toml:7`、`src/maef/__init__.py:2` 均 0.5.7；`python scripts/verify_skill_sync.py` 返回 PASS/exit 0 |
| 当前 checkout | `git status --short --branch` 仅显示本目录未跟踪；未更改产品/正式 Skill |

## 历史文件及原始实验

| 文件/声明 | 当前状态 | 影响 |
|---|---|---|
| `review.md` | 缺失 | 无法核对上一轮 V3 评审逐条发现与原文结论。 |
| 旧 `SHA256SUMS` | 缺失；本轮新清单不冒充旧清单 | 无法校验旧原件摘要。 |
| `probe.log` | 缺失 | 无法复算旧实验轨迹。 |
| `retest.log` | 缺失 | 无法复算旧复测结论。 |
| V1/V2 完整正文 | Issue 指向资料空间；本地未取得完整原文 | 只能依据 Issue 中 V2 摘要及当前仓库规则复核。 |
| V2 独立复核报告 | 原件未取得；Issue 声称 SHA-256 `91baec185503a16f82deb8fdc20a95ee0103fd444649e7ba67372b303f1b4c56` | 摘要可定位声明，不能认证原报告。 |

历史证据完整性为 **UNKNOWN**；不伪造或替代原件。缺失不会自动使当前设计为 FAIL，但限制“完整吸收原评审”的可证明性。

本轮未执行产品测试或真实 Agent 行为实验。`SHA256SUMS` 只列本轮实际存在的本地文件；生成时间和 Git 状态由评审正文记录，文件摘要只证明字节一致性，不认证 Reviewer 身份或设计正确性。
