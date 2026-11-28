# 本轮复核证据说明

基准：HIST-001成果13306414；本轮开始97766e6。核心源码/原十项ADR/既有核心契约不变。

- recheck.py / commands.json：本轮重新执行当前15项+配置、历史新副本49项、contracts26项、测试收集及两组原缺陷探针；记录解释器、cwd、PYTHONPATH、实际模块导入位置、命令、退出码、stdout/stderr。
- original-integrity.json：历史原件与原asset-manifest对比通过；执行只在新临时副本。
- capability-evidence.yaml：17能力共96个源码/测试符号引用（允许同符号用于多能力），绝对路径、行号、sha及四轴边界；无测试的能力明确列空，不伪造测试覆盖。
- sqlite_readonly_probe.py / sqlite-readonly-result.json：仅临时SQLite原语试验；只读读/拒写/中断重读/缺库不创建和前后文件状态；没有OS挂载/系统调用审计证明，不是P0扫描器验收。
- knowledge_boundary_probe.py / knowledge-boundary-result.json：direct API CRLF错误与source_ref只在DB的合成重现；未改原件/当前源码，未创建真实批准。
- p0-01-scenarios.yaml：DESIGN_ONLY_NOT_EXECUTED；19族33个候选验收场景，不是新增测试已通过。AC-18外部故障注入会改变夹具源，仍要求scanner_writes=0。
- review_checks.py / review-check-result.json：核验上述符号、十项ADR原文快照、P0索引摘录/摘要、JSON示例、矩阵/场景覆盖、建议数量及核心改动范围。PASS仅指资料检查，不是新契约实现通过。

执行命令见分阶段执行计划第3节；所有结果保留实际退出码。后续路径未创建的任务命令在计划中标为未来/NOT_RUN，不可当本轮执行证据。测试数量不能相互替代：49项使用运行层Fake/Mock/PatchRunner；26项参考层只对参考实现负责；15项不覆盖新只读入口。
