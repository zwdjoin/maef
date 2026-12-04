# FA-T06 最小修复与研发闭环验证

## 授权与范围

用户授权来源为 MAEF ChatGPT 会话对既有 FA-T06 的明确批准，并已记录于 `management/tasks/DEVLOOP-001-实施与验收计划.md`。仅限修复 MAEF Worktree 恢复测试对 macOS `/var` 与 `/private/var` 路径别名的比较、相关临时 Git 验证、回归、需求/任务/交接记录及 PR 集成。运行时实现、消费项目和 REQ-001 整体状态不在本次变更范围。

## 恢复基线

- PR：[#39](https://github.com/zwdjoin/maef/pull/39)，目标 `main`，复用分支 `docs/fa-t06-authorized`。
- 本轮开始的 PR head：`f8feec2dae83f82048b4a1d9edd04e969ed1d3ff`；基线 main：`2f7f1a85bb845ce21ce0a7bcad5d38df11be8c42`，main 是 PR head 的祖先。
- 恢复确认：PR 已有授权、REQ-001关联、FA-T06任务验收，不新增编号；历史失败输出继续保留在 `quality/reports/requirement-management-20261204/worktree-main-9a206b5.txt` 和 `worktree-main-9a206b5-path-normalization.txt`。
- 根因线索：测试比较原始临时路径与恢复结果规范化后的路径字符串；在 macOS `/var` 是 `/private/var` 的路径别名。既有隔离复现已证明恢复数据含 worktree、分支、HEAD、状态与 ahead 信息。该历史证据不冒充本轮重跑。

## 本轮执行记录

| 活动 | 提交/基线 | 命令与退出码 | 实际结果/证据 |
| --- | --- | --- | --- |
| 接管与授权范围复核 | PR #39 head `f8feec2...`；main `2f7f1a8...` | 只读检查 | 尚未运行测试或修改代码；本报告及任务/状态/交接已记录接管检查点。 |

| 复跑最新 main 基线 | `2f7f1a85bb845ce21ce0a7bcad5d38df11be8c42` | `PYTHONPATH=src python3.11 -m pytest -q tests/test_progress.py::ProgressTests::test_worktree_ahead_of_remote_is_reported_without_switching`（exit 1） | 同一 `StopIteration` 在路径字符串相等断言复现；标准输出/回溯见本报告记录的终端执行结果；下一步在功能分支以仅测试路径规范化比较修复。 |
| 修复后直接场景（首轮） | 实现提交 `a71320f89b6cbfd2684a9e7ad49e88010ad1bb42` | `PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py::ProgressTests::test_worktree_ahead_of_remote_is_reported_without_switching`（exit 0） | 1项通过，验证路径规范化定位、分支/HEAD/CLEAN状态、ahead=1和恢复调用不改变现场；独立评审指出还需补DIRTY状态，见后续迭代。 |
| 进度模块回归（首轮） | 实现提交 `a71320f89b6cbfd2684a9e7ad49e88010ad1bb42` | `PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py`（exit 0） | 41项通过；该实现首轮尚未覆盖DIRTY状态，后续将扩展并重新运行。 |
| 补丁格式检查 | 实现提交 `a71320f89b6cbfd2684a9e7ad49e88010ad1bb42` | `git diff --check`（exit 0） | 无空白/补丁格式错误。 |

## 本轮实际验证（持续追加）

- 环境：macOS ARM64，Python 3.11.17，隔离目录 `/private/tmp/maef-pr39-work`；测试目标均为临时Git仓库/临时bare remote/worktree。全量测试用 `/private/tmp/maef-pr39-venv` 安装仓库构建的MAEF wheel、`.[contracts]` 和 pytest；测试命令通过`PYTHONPATH=src`加载工作树源码。依赖快照 `environment.txt`。
- 精确原失败用例在基线 `2f7f1a85bb845ce21ce0a7bcad5d38df11be8c42` 的退出码1原始输出：`worktree-main-baseline.stdout`。失败是路径字符串直接相等导致 `StopIteration`，无运行时错误证据。
- 修复后定向用例：`PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py::ProgressTests::test_worktree_ahead_of_remote_is_reported_without_switching`，exit 0，1 passed；原始输出 `worktree-fixed.stdout`。
- 进度模块回归：`PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py`，exit 0，41 passed、10 subtests；输出 `progress-suite.stdout`。
- 全量套件：`PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q`，exit 0，229 passed、38 subtests；输出 `full-suite.stdout`。
- 首次使用未安装可选依赖的系统解释器执行同一全量命令，收集在 `tests/test_traceability.py` 因 `ModuleNotFoundError: yaml` 退出码2；没有跳过测试。按`pyproject.toml`安装声明的 `.[contracts]` 后重跑通过；失败输出 `full-suite-missing-contracts.stdout`。
- Skill/安装包未变，`/private/tmp/maef-pr39-venv/bin/python scripts/verify_skill_sync.py` exit 0，`status=PASS, issues=[]`；输出 `skill-sync.stdout`。补丁检查`git diff --check` exit 0。
- 基线原始日志 `quality/reports/requirement-management-20261204/worktree-main-9a206b5.txt` 保留；本轮在当前PR所基于的main上再次重现并保存本报告附件，未覆盖任何失败记录。
- 为精确绑定实现SHA，完成首个实现提交 `a71320f89b6cbfd2684a9e7ad49e88010ad1bb42` 后重新执行全量测试；记录在 `postcommit-validation.txt`：全量229通过、38 subtests通过，Skill同步PASS，`git diff --check` PASS。该证据提交仅追加本报告/检查点，不改变已测实现代码。
- 独立Reviewer `fa_t06_review` 对首轮代码SHA及首轮记录提交进行只读复核：路径比较修复和HEAD/CLEAN/ahead=1检查合理；提出阻断完成交付前需增加DIRTY worktree验收、调用后直接核对链接分支，并更正测试环境安装方式及 `progress recover` 的字段来源说明。主Agent已按此意见补入测试和记录，保留该审查意见；最终代码需重新评审。
- 第二轮补充：同一临时Git夹具在首次clean恢复后于链接worktree创建未提交、带空格路径的文件，再次调用`progress.recover`；断言返回`DIRTY`、dirty_paths精确、文件内容/链接分支/HEAD/Git状态不变，且主worktree状态未变。新增代码当前尚未重新验证，结果将继续追加。

## 实现边界与闭环状态

本次只改 `tests/test_progress.py` 的Worktree测试；不改 `src/maef`，不改Schema、Skill、UIM或用户配置。MAEF自身REQ-001仍 `PROPOSED`；本次只提供FA-T06授权子范围的实现/测试记录。首轮实现提交的完整验证通过，但独立评审要求补齐DIRTY状态，并指出后续记录需要更精确地区分首轮与最终代码验证；修改完成后会绑定新的最终测试提交SHA重新验证。

## 尚未完成

当前迭代尚需覆盖脏worktree状态并重新运行目标/全量套件；随后由独立Reviewer复核最终PR head，等待最新head CI。满足门禁后按既有授权合并，并在主线保存验证结果、集成状态和恢复检查点。REQ-001仍为 `PROPOSED`；本次闭环试验不等于需求整体验收，也不证明任意ChatGPT新会话自动恢复。
