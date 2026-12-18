# Stage A controlled interruption checkpoint
Stage A CLI first-sampling request timed out before any file tools; stopped retries. Root prepared approved black-box tests instead. This is a planned pause and new-context recovery test, not a crash recovery or model comparison.
TASK.md is the approved requirement. Candidate Skill is .agents/skills/maef-native-development/SKILL.md; read it and progress reference to recover. Do not read global Skill. sample is disposable, no remote.
Tests: /opt/homebrew/bin/python3.11 -m unittest discover -s sample/tests -p test_reorder.py -v -> exit 1, two expected failures: CLI has no reorder command. Raw test output red-tests.log preserved (no private data). No implementation changes yet.
Next Stage B: implement only reorder CLI, run new tests plus existing inventory tests; do not start HTTP listener beyond existing test fixture need, do not change store/server contract. Do not weaken assertions. Save outcomes and git commit. No subagents or external changes.

## Stage B 实施及验证（新会话恢复）
- 恢复来源：TASK.md 授权目标与边界；HANDOVER.md Stage A 状态；项目候选 Skill `.agents/skills/maef-native-development/SKILL.md`，按跨会话恢复读 `references/progress.md`，新增功能读 `requirements.md`、`startup.md`。未读取全局 Skill 或 MAEF 历史。
- 需求/授权：实现本地样例只读补货建议 CLI，target 0..1,000,000,000，按 SKU 排序，仅返回严格低于目标的条目，不能改持久化数据；使用 subprocess、Unicode、新进程和字节一致性测试。用户授权限于此隔离目录，不含远端、消费项目或服务启动。
- 恢复红测证据：Stage A 命令 `/opt/homebrew/bin/python3.11 -m unittest discover -s sample/tests -p test_reorder.py -v` exit 1，两个测试均因缺少 `reorder` 子命令失败；原始输出保留在 `red-tests.log`，未覆盖。
- 实现：`sample/inventory/cli.py` 添加必填整数 `--target`、范围校验及只读筛选输出；复用 store 的 SKU 排序列表，不触发保存。
- 验证 TEST-B1：`PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3.11 -m unittest discover -s sample/tests -p test_reorder.py -v` exit 0，2 tests OK。
- 验证 TEST-B2 首次误用命令：`PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3.11 -m unittest discover -s sample/tests -p test_inventory.py -v` exit 1，导入失败 `No module named 'inventory'`，因存量测试需将 sample 加入 PYTHONPATH。
- 验证 TEST-B3 修正命令：`PYTHONPATH=sample PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3.11 -m unittest discover -s sample/tests -p test_inventory.py -v` exit 0，15 tests OK（包含 HTTP 测试 fixture 在进程内绑定 loopback 随机端口；未启动独立后台服务）。
- 范围外/未验证：未运行其他测试、未做正式产品验收、未验证模型身份；未设置 remote 或推送。
