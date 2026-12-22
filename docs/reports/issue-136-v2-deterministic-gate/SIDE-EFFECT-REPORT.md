# 副作用与现场保留报告

## 范围

所有实验项目都在 `/tmp/maef-v2-a-runtime/projects/<Fixture-ID>` 临时路径。MAEF 安装在独立 venv。没有在 MAEF 产品工作树或 UIM、IMU Analyzer、AECC、QuantStudio 等消费项目上执行 CLI 命令或写入任务状态。

## 允许的写入

- 初始化合成 Git 项目和虚构源码/测试证据文件。
- B01–B10 fixture 的 Progress v2 初始化与记录，仅写在对应临时项目。
- B09 制造一次 stale-revision 拒绝；B10 在 fixture 中显式记录 PLANNED→READY 状态变化。
- 归档 fixture JSON、CLI 原始 stdout/stderr、退出码、项目文件 SHA 清单、Git status 和报告。

fixture 标记均为 `TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE`。记录中的测试命令没有执行。

## 禁止副作用核查

- 无正式任务、正式需求或授权状态变更。
- 无消费项目写入、代码修改、测试命令实际执行、Runner 启动、Lease/权限行为主张、PR 创建、合并或发布。
- B01–B09 查询前后 manifests 对照显示项目文件 SHA 不变；Git status 一致。B08 无账本与损坏账本均未被自动初始化/修复。
- B09 stale revision 拒绝前后 `.maef/progress.json` SHA 均为 `6f5a8502dbe2e30b55b1f8756a63086bfab9d19a33474cdb648d5631a49531d4`；检查后 ledger revision 仍为 1。
- B10 中记录命令本身是授权范围内 fixture 的显式更新，revision 1→2；查询只反映新状态。它不验证自动触发或调度。

## 异常与清理

V2-A 执行期间的异常日志、fixture 和现场都保留在 `logs/` 与 `fixtures/`；临时项目和独立 venv 保留在 `/tmp/maef-v2-a-runtime/` 供复核。没有清理或修复损坏 ledger。归档材料不依赖临时项目仍然在线：fixture 输入、完整命令/输出及前后 SHA 已归档。若未来清理临时目录，应先复核本报告归档并单独确认。
