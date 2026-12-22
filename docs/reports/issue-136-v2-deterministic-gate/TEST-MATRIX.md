# V2-A 实验矩阵

源 commit `756d72cb667af8b8c357be159cb9547ddbd0392e`，MAEF `0.5.7`。每个 `fixtures/<ID>.json` 是含 `TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE` 标记的 fixture 定义；实际输入快照及特殊输入也都归档在 `fixtures/`，所有文件 SHA-256 见 `fixtures/SHA256SUMS` 和本报告根目录 `SHA256SUMS`。

每个 B 项 `.md` 给出 fixture ID/SHA、预期/实际、结论与失败条件。对应 `logs/<ID>.log` 保存逐条完整 argv、stdout、stderr、退出码；`*-before.json` / `*-after.json` 保存执行前后文件 SHA-256 与 Git status。B09/B10 的特殊快照输入也已归档。日志中的 `/tmp/maef-v2-a-runtime/projects/` 都是一次性 fixture。

Fixture 定义 JSON 与实际传给 `progress record` 的快照是分别归档的：`fixtures/<ID>.json` 与 `fixtures/<ID>-snapshot.json`；二者 SHA 均在 `fixtures/SHA256SUMS`。B09 stale 输入、B10 更新输入及 B08c 损坏 ledger 字节也分别归档并校验。

| ID | Fixture IDs | 预期核心字段/退出码 | 实际判定 | 原始记录 |
|---|---|---|---|---|
| B01 | B01 | check VALID/0；tasks OK/0，rev 1，candidate true | PASS | `B01.md`, `logs/B01.log` |
| B02 | B02 | PROPOSED reference；VALID/0；candidate false | PASS | `B02.md`, `logs/B02.log` |
| B03 | B03 | dependency-incomplete false；independent ready true；recover 1/NEEDS_REVALIDATION | PASS | `B03.md`, `logs/B03.log` |
| B04 | B04a-undeclared, B04b-empty | 未声明 UNKNOWN_NEEDS_REVIEW/false；明示空列表 CURRENT/true | PASS | `B04.md`, 两份日志 |
| B05 | B05a-not-run, B05b-fail, B05c-pass | NOT_RUN/FAIL false；PASS/current true | PASS | `B05.md`, 三份日志 |
| B06 | B06-planned, ready, in_progress, verifying, done, blocked, cancelled | 七阶段分别 false/true/true/true/false/false/false；check/tasks 0 | PASS | `B06.md`, 七份日志 |
| B07 | B07 | candidate true 为只读信息；查询不写文件 | PASS | `B07.md`, `logs/B07.log` |
| B08 | B08a-valid, b-no-ledger, c-malformed, d-independent-blocked, e-repeat-read | 五项见 `B08.md`；含缺失/损坏保守响应和重复查询稳定性 | PASS | `B08.md`, 五份日志 |
| B09 | B09 | stale revision 拒绝 2；账本 SHA 完全一致；最终 VALID/1 | PASS | `B09.md`, `logs/B09.log` |
| B10 | B10 | 两次显式查询 rev 1/PLANNED/false → rev 2/READY/true | PASS | `B10.md`, `logs/B10.log` |

## 完整命令和参数

所有命令都保存在每项原始 `.log`，没有简写成未执行的模板。通用完整命令形式：

```sh
/tmp/maef-v2-a-runtime/venv/bin/maef progress init --project /tmp/maef-v2-a-runtime/projects/<ID> --project-id fixture --schema-version 2
/tmp/maef-v2-a-runtime/venv/bin/maef progress record --project /tmp/maef-v2-a-runtime/projects/<ID> --input /tmp/maef-v2-a-runtime/<ID>-snapshot.json --expected-revision 0 --note 'record synthetic fixture'
/tmp/maef-v2-a-runtime/venv/bin/maef progress check --project /tmp/maef-v2-a-runtime/projects/<ID>
/tmp/maef-v2-a-runtime/venv/bin/maef progress tasks --project /tmp/maef-v2-a-runtime/projects/<ID>
```

`<ID>` 是对应 fixture 的完整字面 ID；B04–B08 子项各自有独立路径。B09 stale revision、B10 第二次状态更新及 B03/B08 recover 参数见对应日志。原始日志是实际 argv 的最终权威记录。

## 判定口径

- 自动 FAIL：退出码或关键 JSON 状态/字段与项内预期不符；拒绝操作更改账本字节；只读查询产生或删除项目文件；错误输入被静默修复；fixture 标记或 hash 不符。
- 允许退出 1/2 的边界：仅当项内明确预期对应 `NEEDS_REVALIDATION`, `ERROR`, `MALFORMED` 或 revision conflict。非零码和 stderr 均保留。
- 副作用范围：B01–B09 的操作只读查询期，账本/项目文件 hash 应稳定；B10 有明确的一次 fixture-only 记录状态变化，查询自身不写；任何产品或消费项目副作用均禁止。
- 异常处理：停止该项后保留 fixture、输入快照、日志、前后清单和临时项目；不自动修复/清理错误账本。其他独立项可继续。
