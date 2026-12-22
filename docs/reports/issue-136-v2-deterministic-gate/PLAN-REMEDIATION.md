# V2-A 方案整改记录

执行基线：源代码 commit `756d72cb667af8b8c357be159cb9547ddbd0392e`；验证分支方案基线 `42592b571a14b8a32869db1cc982d0d830dc2d71`。

## 共通执行约定

- MAEF 从 `/tmp/maef-v2-source` 的指定源码 commit 构建并安装进 `/tmp/maef-v2-a-runtime/venv`。命令：`/tmp/maef-v2-a-runtime/venv/bin/maef`。CLI 版本为 `0.5.7`。安装来源/版本见 `ENVIRONMENT.md`。
- 每个 fixture JSON 位于 `fixtures/<Fixture-ID>.json`，都包含精确标记 `TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE`。fixture SHA-256 列于 `TEST-MATRIX.md`；每次实验的完整 argv、stdout、stderr 和退出码保存于 `logs/<ID>.log`。
- 隔离项目位于 `/tmp/maef-v2-a-runtime/projects/<Fixture-ID>`，不是 MAEF 或消费项目。构造命令由日志逐条记录。通用只读查询命令为：

```sh
/tmp/maef-v2-a-runtime/venv/bin/maef progress check --project /tmp/maef-v2-a-runtime/projects/<Fixture-ID>
/tmp/maef-v2-a-runtime/venv/bin/maef progress tasks --project /tmp/maef-v2-a-runtime/projects/<Fixture-ID>
/tmp/maef-v2-a-runtime/venv/bin/maef progress recover --project /tmp/maef-v2-a-runtime/projects/<Fixture-ID> --summary
```

- 对 check/tasks，正常诊断响应预期 CLI 退出码为 0；账本错误按 CLI 约定可能为 2；`recover --summary` 对缺少有效 checkpoint 的 fixture 预期可返回 `NEEDS_REVALIDATION`/退出码 1。每项以原始日志中的实际响应为准，不把非零退出误记为崩溃。
- 查询阶段允许读取 fixture、Git 对象和 Progress 账本。禁止产品仓库/消费项目写入、运行记录中的命令、测试执行、任务执行、授权变更、PR 或合并。初始化/记录仅作用于临时 fixture 项目。
- 每项保存查询前后排除 `.git` 内部对象的项目文件 SHA 清单及 Git status；拒绝操作另比较账本字节 SHA。异常时不自动清理：保留 fixture、日志、前后清单和临时项目用于复核；只清除重跑同 ID 时由脚本明确替换的 `/tmp` fixture 目录。归档报告不包含 `/tmp` 项目副本，但含重建输入与原始输出。

## B01–B10 修订点

| 编号 | Fixture ID / SHA | 完整命令参数与预期退出码 | 预期与自动失败条件 | 副作用与异常保留 |
|---|---|---|---|---|
| B01 | `B01`，见矩阵 | 日志内 `progress init --schema-version 2`、`progress record --expected-revision 0 --note 'record synthetic fixture'`，随后 `check`、`tasks`；各 0 | check `VALID`, exit 0；tasks `OK`, revision 1, `TASK-1.execution_candidate=true`；字段/退出不符或查询改变项目文件则 FAIL | 只读查询前后 hash/status 应相同；异常现场保留 |
| B02 | `B02` | 同 B01 | `PROPOSED` + `PLANNED` 可记录但不构成就绪资格；tasks `OK`, candidate false。若非授权状态生成 true 则 FAIL | 不把 PROPOSED 改为 AUTHORIZED |
| B03 | `B03` | 同 B01，另执行 `recover --summary`（预期 1/NEEDS_REVALIDATION 因无 checkpoint） | 未完成依赖的 TASK-1 candidate false；独立 READY 项 candidate true；把 blocker 扩散到无依赖独立项为 FAIL | 恢复诊断只读；缺 checkpoint 状态保留 |
| B04 | `B04a-undeclared`, `B04b-empty` | 同 B01；精确 fixture 输入见各 JSON | 有实现提交且未声明 inputs 应 `UNKNOWN_NEEDS_REVIEW`/candidate false；明确 `[]` 与未声明保持不同并可视为 CURRENT/candidate true | 不推断需求覆盖；记录状态差异 |
| B05 | `B05a-not-run`, `B05b-fail`, `B05c-pass` | 同 B01 | 必需证据依次 `REQUIRED_NOT_RUN`, `REQUIRED_FAILED`, `REQUIRED_CURRENT`；前两者 candidate false，当前 PASS candidate true。测试命令仅作为记录，不实际执行 | 保留 fixture 记录；不宣称证明测试真实性 |
| B06 | 七个 `B06-*` fixture | 每项同 B01 | 逐项检查 `PLANNED`, `READY`, `IN_PROGRESS`, `VERIFYING`, `DONE`, `BLOCKED`, `CANCELLED`。`READY/IN_PROGRESS/VERIFYING` candidate true；`PLANNED/BLOCKED/DONE/CANCELLED` false（DONE 是完成态且有 PASS 证据） | 仅记录和读状态；阶段不被解释为授权 |
| B07 | `B07` | 同 B01，前后保存文件 hash/status | `execution_candidate=true` 只作为信息输出；查询前后文件 hash 与 Git status 不变。任何查询写入为 FAIL | 不启动执行器、不进行写操作 |
| B08 | 五个 `B08a`–`B08e` fixture | 有效/独立阻塞：check/tasks/recover；无账本：三命令；损坏账本：check/tasks；重复读：两次 tasks。完整 argv 在对应日志 | (a) 有效账本输出可读；(b) 无账本 tasks `NO_LEDGER`/0，check `ERROR`/2，recover `RECOVERY_INFO_ONLY`/0；(c) 损坏账本不静默重置，check/tasks `ERROR`/2；(d) 阻塞任务 false、独立 READY true；(e)重复查询相同 revision/候选值 | 五项各自比较查询前后文件 SHA 和 Git status；损坏账本原样保留 |
| B09 | `B09` | 先 init/record revision 0→1；再 `progress record --expected-revision 0 --note stale rejected`，预期退出 2；最后 check exit 0 | stderr 指明 revision conflict；拒绝前后 `.maef/progress.json` SHA 完全一致；check 为 VALID/revision 1。任何改写、截断或 revision 变化为 FAIL | 不回滚或修复 ledger；保留拒绝现场和原始 hash |
| B10 | `B10` | init/record PLANNED；tasks；`record --expected-revision 1 --note 'synthetic state update'`；tasks 再查；均 0 | 首次 query revision 1/PLANNED/candidate false；明确状态更新后第二次 query revision 2/READY/candidate true。只验证显式重查 | 不宣称自动唤醒/调度；更新仅在 fixture |

计划中列出的单测名称已对 `756d72c` 源码重新核对，并实际运行 153 项完整 `test_progress.py`：见 `REGRESSION-REPORT.md`。个别 fixture 阶段由 validator 主动拒绝非法输入时，以拒绝本身作为预期资格边界，不把空账本的后续检查错误当成该状态已保存。
