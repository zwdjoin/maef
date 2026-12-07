# MAEF Issue #94 集成与消费项目复验

## 结论

- `REVIEW_PASSED`：独立 Agent 技术评审通过，绑定 PR 最终 Head `81fd8545b40fe7afe5fd9e123f8615c577a8996f`。GitHub 正式 review submissions 为空，二者不混同。
- `MERGED`：PR #96 以 GitHub Merge Commit 合入。
- `INTEGRATION_VERIFIED`：Merge Commit 为 `e89ca1ab957ca6d97bc9641628c4d05082920d66`，双父分别为 base `b279b1fb4ae11f17ce8cfedbd6c91c37c22cb986` 与 PR Head `81fd8545b40fe7afe5fd9e123f8615c577a8996f`；PR Head 是 main 的祖先。
- `CONSUMER_VERIFIED`：合并后的 MAEF 0.3.13 在 IMU Analyzer PR #45 案例中实际识别了陈旧交接摘要与 revision 87 checkpoint。

## 实时集成审查

仓库 `zwdjoin/maef`，目标 `main`。合并前 PR #96 为 OPEN、可合并，Head 为 `81fd8545b40fe7afe5fd9e123f8615c577a8996f`，Base 为 `b279b1fb4ae11f17ce8cfedbd6c91c37c22cb986`。最终 diff 涉及恢复实现、CLI summary、专项测试、Skill manifest、版本元数据和实现报告；没有扩大到 #95，也没有修改消费项目。

PR Head 对应 Actions run #336：Docs 的 `document-contract` 以及 Python 3.11、3.12、3.13 的 `base` 与 `contracts` 六个 job 全部通过。独立技术评审明确绑定同一最终 Head，无未解决阻断。GitHub 正式 review submissions 为 0；PR 描述保存的是 Agent 技术评审结论，并未声称其为 GitHub 账户审批。Rulesets API 返回空列表；经典 main protection 接口返回 403 `Resource not accessible by integration`，因此当前连接无法读取其完整配置。此次通过标准 GitHub Merge API、指定 `merge_method=merge` 和 expected Head 发起合并，未使用绕过方式，GitHub 接受了合并。

## 合并后主线与版本

- PR 状态：MERGED。
- Merge Commit：`e89ca1ab957ca6d97bc9641628c4d05082920d66`。
- 合并后 main：`e89ca1ab957ca6d97bc9641628c4d05082920d66`。
- Merge Commit 父节点：`b279b1fb4ae11f17ce8cfedbd6c91c37c22cb986`、`81fd8545b40fe7afe5fd9e123f8615c577a8996f`。
- `git merge-base --is-ancestor 81fd8545b40fe7afe5fd9e123f8615c577a8996f origin/main` 退出码 0。
- `pyproject.toml`、`maef.__version__`、Skill `framework_version` 均为 `0.3.13`；manifest 中 57 个 runtime file SHA-256 全部匹配。
- `python scripts/verify_skill_sync.py` 输出 PASS，退出码 0；`PYTHONPATH=src python -m maef --version` 输出 `maef 0.3.13`。
- 合并后 Actions run #337 的 MAEF Python CI 与 MAEF Docs 均成功。
- 未创建 Tag 或 GitHub Release。合并记录本身由 PR #97 归档；依据 MAEF 每个含文件变更 PR 的补丁版本规则，该纯文档 PR 将同步版本元数据至 0.3.14，但不修改运行时功能。PR #96 的功能交付版本仍为 0.3.13。

## IMU Analyzer PR #45 真实案例

验证仓库：`zwdjoin/imu-analyzer` 的只读 checkout，branch `main`，HEAD `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。测试使用 MAEF main 的 0.3.13 源码：

```sh
PYTHONPATH=<MAEF-0.3.13-main>/src python -m maef progress recover \
  --project <IMU-Analyzer-main> --remote --summary
```

实际退出码为 1，recover 状态为 `NEEDS_REVALIDATION`；这是恢复器发现待复核状态的结果，不是测试套件失败。stderr 为空。stdout 为 503,414 字节，SHA-256：

`ea6524206157f3b41ed9a18bcb6ebf979f2e141002194d5e8b151b0c7eea07b7`

完整输出保存在执行环境临时目录 `/tmp/maef-issue94-main-recovery.stdout`，没有复制进 MAEF，避免把 IMU 中其他项目状态混入 MAEF 仓库。主要诊断：

1. `HANDOVER.md` 第 12 行的当前入口 `当前恢复入口（M4）` 记录 PR #45 为 OPEN；实时事实为 MERGED。最终 PR Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`，Merge/main `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`，mainline 集成验证为 VERIFIED，finding `CURRENT_SUMMARY_PR_ALREADY_MERGED`。
2. checkpoint revision 87 记录 commit `dd1906c12e4e1ddeb8252aee9521f3c1913eef5b`、状态 `WAITING_FOR_MERGE`。PR history membership 为 VERIFIED，merge 在 mainline 为 VERIFIED，但旧 checkpoint 不是 squash merge 的祖先，finding `CHECKPOINT_STALE_AFTER_MERGE`。
3. `M4-EMBEDDED-COLLECTOR-C4` 保持 `IN_PROGRESS`；正式验收 `UNKNOWN_NOT_INFERRED`。未写回 Progress/HANDOVER、未改任务状态、未执行真实 TBOX 验收。
4. 验证前后 IMU HEAD、branch、refs、worktree status 相同。HANDOVER 和 Progress 原文件 SHA-256 分别持续为 `41cbc5342c82af890028ad5965bb641d4b3d027992748bf3bd43d96b1ca6530e` 与 `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`。

## Issue 状态

- #94：已关闭，状态原因为 completed；评论已记录 PR #96、Merge Commit、CI、版本与真实消费恢复结果。
- #48：保持 OPEN / VERIFYING；已评论记录本次能力验证，不据此关闭整个消费项目验收。
- #95：保持 OPEN / PROPOSED；没有实施或修改其代码。

MAEF 根目录 `.maef/progress.json` 历史 revision 11 未改写。它仍存在先前已知的历史 Git 对象完整性问题，不用于伪造本轮进度；当前状态与交接记录指向 PR、CI、验证报告和实时 Issues。
