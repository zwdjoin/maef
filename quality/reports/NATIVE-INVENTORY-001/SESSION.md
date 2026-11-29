# 原生协作运行记录

日期2026-11-29（Asia/Shanghai），本机macOS ARM64。用户授权实际小系统原生多Agent开发与技能改进。主Agent选定本地库存CLI/HTTP系统，边界见examples/native_inventory/CONTRACT.md。

基线5be6c3e1e9dc3982ff670fa90dc340965db6c7ae；契约准备提交1207e2bac914296f5cb6517d35fccbaa38d46808；分支validation/native-inventory-20261129，独立worktree /private/tmp/maef-native-inventory-20261129。现有MAEF核心、UIM、全局Skill/宿主配置不改。

主Agent实际调用Codex原生collaboration.spawn_agent，并收到三个运行中的task名：
- /root/inventory_storage：独占inventory/store.py，持久化/文件锁/验证；只用临时数据验证。
- /root/inventory_transport：独占cli.py、server.py、__main__.py及示范README，依赖先定接口。
- /root/inventory_tests：独占tests/，从契约独立构造CLI真实子进程/HTTP loopback/并发用例。

各Agent收到同一准确契约和分支路径、要求先核对cwd/HEAD，不得git add/commit、不得写其他Agent路径。主Agent拥有shared.py、契约、CI、技能和工程状态；负责稳定集成后提交。原生实例是实际调用，不是脚本模拟或后台scheduler；共享操作系统身份及工作目录，不是权限隔离/不同凭据证明。

已发现的集成事实：pytest.ini限定testpaths=tests，现有CI仅显式运行维护tests目录；新示范的examples/.../tests不会自动进入CI。主Agent为CI增加显式unittest入口，后续用实际执行验证，不将维护层全绿代替示范验收。

独立评审将在实现提交固定后由未写实现的原生Agent执行；过程、命令和未关闭问题记录在本目录后续证据中。未启用自动合并、发布、数据库迁移或真实项目部署。
