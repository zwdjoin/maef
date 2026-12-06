# #74 隔离探针证据

- MAEF 源码基线：`3fbfdb5d886ff7e814f0c698c700e564f563e733`（本地 source checkout 与该 SHA 相同）。
- 发行 CLI：`maef 0.3.1`；解释器 Python `3.11.17`。
- 执行驱动：`local temporary probe driver`，它使用 MAEF `tests/test_progress.py` 中的现有临时 Git fixture 帮助方法，为每个场景创建独立项目；没有修改 MAEF 账本或消费项目。
- 命令模板：`maef progress recover --project <isolated-fixture> --summary`；每条 JSONL 记录包括该子进程的完整 stdout JSON、stderr、退出码、场景配置和基线提交。
- 完整机器输出：[`issue74-probes.jsonl`](issue74-probes.jsonl)。第二场景在本次补证中纠正为 `allowed_paths=["docs/*"]` 且变更 `docs/requirements.md`；第三场景保持允许范围 `src/*`、变更范围外的同一验证输入。
- 评审发现首次报告没有持久化这些原始结果，且第二/第三场景被描述成内/外范围，但首次执行的两者都在范围外。本轮按评审要求重跑七场景保存结果；修订后的第二场景确实在允许范围内，退出 1 / `NEEDS_REVALIDATION`。其余六个结果仍符合报告所列预期。

JSONL 输出会包含临时 fixture 路径以便溯源；路径指向系统临时目录，不是 MAEF 或 IMU 正式项目路径。
