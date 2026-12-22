# V2-A 独立证据审计发现

本次由主 Agent 审核原始材料，并另由非作者 Reviewer 对 V2-A 目录只读复核。Reviewer 范围与结论摘要另见 `INDEPENDENT-REVIEW.md`。

## F-01 — 环境 provenance 日志含失败路径（MEDIUM）

- 证据：V2-A `logs/environment-verification.log` 中 `$ direct_url` 返回 `No such file or directory`；路径遗漏 `site-packages`。V2-A `ENVIRONMENT.md` 复现了同一错误路径。报告称 direct_url 已核验，但其归档命令实际失败。
- 审计补查：本次正确读取 `/tmp/maef-v2-a-runtime/venv/lib/python3.12/site-packages/maef_core-0.5.7.dist-info/direct_url.json`，内容指向 `file:///tmp/maef-v2-source`；该 clean worktree HEAD 为 `756d72cb667af8b8c357be159cb9547ddbd0392e`，模块版本为 0.5.7。故源身份被本次补证，但原始证据仍有路径错误。
- wheel SHA `dd9089...` 只出现在构建输出/文字记录，wheel 文件未归档，无法独立重算。
- 结论：源码身份 **PASS（本次补证）**；V2-A 原始 provenance 证据完整性 **PARTIAL**。不判为版本混淆或源身份 FAIL。

## F-02 — V2-A B02 授权状态实验存在阶段混杂（MEDIUM）

- V2-A `B02.json` 的 change 是 PROPOSED，task 是 `PLANNED`。candidate=false 也会由 PLANNED 阶段单独导致，因此该记录不能单独证明授权状态使候选为 false。
- 本轮补充 B02-R1/R2/R3：R1 READY+PROPOSED 被 Progress record 拒绝，R2 READY+AUTHORIZED 返回 candidate=true，R3 READY+REVOKED 因数据模型枚举不支持而拒绝。此举补强了授权记录门槛证据，但 R1/R3 未能形成有效 ledger 后的查询结果。
- 结论：V2-A 对授权 gate 的原结论需限缩；补充后 Progress record 对 READY+PROPOSED 有明确拒绝证据，AUTHORIZED 候选得到正向查询证据；撤销状态仍不支持。

## F-03 — B01–B10 记录与原始 CLI 输出一致（PASS）

- 两份 V2-A SHA 清单从其所在目录执行均通过：主清单 142 项、fixture 清单 50 项。
- 23 个 CLI `--input` 路径与归档 snapshot 文件字节一致，wrapper SHA 与各日志记录的 SHA 一致。
- 退出码/关键状态与 B01–B10 说明一致；B08 recover 的 exit 1 对应 `NEEDS_REVALIDATION`，不是遗漏的失败。
- 前后文件清单、Git status 和 B09 SHA 均支持只读/拒绝写入结论；结论只针对已观察路径。

## F-04 — 14/153 Progress 测试执行证据（PASS）

- `regression-targeted.log` 显示 14 tests / OK；`regression-full-progress.log` 显示 153 tests / OK；无 skipped、failure 或 error 行。
- 命令与源版本在 `REGRESSION-REPORT.md` 指明；输出文件保留原始 unittest 结果。本审计没有把这些单测算作 CLI/宿主测试。

## F-05 — 未见自主运行时能力证据（PASS：报告范围表达准确）

V2-A 最终报告把任务发现、宿主闭环、Runner/Lease/fencing、自动调度和正式验收留为未验证；未把 candidate 字段说成执行授权。独立 Reviewer 同意该范围边界。

## F-06 — 独立 Codex 会话/宿主接口当前不可观察（UNKNOWN）

当前 Cloud desktop 清单中没有运行中的 Codex app/window，Chrome/CDP 没有 tab。当前会话不能冒充独立新会话；也没有 Skill 加载回执/完整 runtime write-interception 证据。H01/H02/H06 与 H04/H05/H07 的 runtime 部分需要新的可观测宿主能力。
