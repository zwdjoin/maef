# HIST-001 验证证据

本轮仅评审/验证，不实施运行代码迁移。当前基线 14e5239dec0342e752e1aaddc84c33e204530828；历史快照由 asset-manifest.json 精确识别，无历史Git来源证明。

- asset-manifest.json：历史源码与Skill原件的逐文件SHA256（含隐藏角色模板，不包含Python缓存）。
- asset-check.json：wheel ZIP完整性、42个maef包文件与原源码一致性、版本轴。
- immutability-check.json：验证后重新散列原件，与初始清单比较无变化。
- baseline-ci.json：实际GitHub查询命令、退出码与基线两项success记录。
- validation.json：逐命令解释器/工作目录/退出码/输出，含15项当前测试、49项历史Core/P2/Bridge、26项contracts、真实CLI probe和独立探针。
- install.txt：历史隔离venv安装真实输出；执行 `python -m pip install -e '/private/tmp/maef-hist-001/source[dev]'`，退出0；Python 3.11 venv创建退出0。
- source-index.json：当前/历史模块函数与类的源码位置，配合矩阵中的符号定位实现。
- scope-check.json：运行源码/既有测试/构建/CI/根约束与基线无差异、分支与标签检查。
- probes.py：评审专用隔离探针，当前模式用当前.venv，historical模式用历史隔离venv。**退出0表示成功复现，不代表产品门禁通过。**
- setup-isolation.py / run-validation.py：本轮实际使用的编排脚本副本；路径明确固定于本机。setup在临时目录已存在时拒绝覆盖。需要复跑时先人工选择新的临时路径并保持命令日志一致，不删历史原件。

复跑要点：使用Python3.11，复制历史源码到新的临时目录，仅在副本安装 `[dev]`；PATH前置对应venv/bin；执行test_core.py/test_p2.py/test_bridge.py，再在contracts目录执行pytest。原始命令与安装版本已记录，不依赖用户全局Python。原件仅散列读取，不启动历史包内真实Runner任务、不访问UIM。

已确认缺陷C-01/C-02/C-03/H-01见评审报告；H-02只是actor文本非可信的边界验证。未验证真实角色加载、真实Codex交付、跨机器同步、生产崩溃与真实P1数据库升级。
