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
| 修复后直接场景（首轮） | 实现提交 `a71320f89b6cbfd2684a9e7ad49e88010ad1bb42` | `PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py::ProgressTests::test_worktree_ahead_of_remote_is_reported_without_switching`（exit 0） | 1项通过，验证路径规范化定位、分支/HEAD/CLEAN状态、ahead=1和恢复调用不改变现场；独立评审指出还需补DIRTY状态，见最终迭代。 |
| 修复后直接场景（最终代码） | `026a25fdd9dd87813ddb458640915c6c4ff956bb` | `PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py::ProgressTests::test_worktree_ahead_of_remote_is_reported_without_switching`（exit 0） | 1项通过；验证路径规范化、clean与dirty链接worktree报告、路径和内容、分支/HEAD，以及两次恢复前后主/链接仓库状态不变。 |
| 进度模块回归（最终代码） | `026a25fdd9dd87813ddb458640915c6c4ff956bb` | `PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q tests/test_progress.py`（exit 0） | 41项通过、10 subtests；原始输出附于`final-validation.txt`。 |
| 全量套件（最终代码） | `026a25fdd9dd87813ddb458640915c6c4ff956bb` | `PYTHONPATH=src /private/tmp/maef-pr39-venv/bin/python -m pytest -q`（exit 0） | 229项通过、38 subtests；原始输出附于`final-validation.txt`。 |
| Skill同步与补丁检查（最终代码） | `026a25fdd9dd87813ddb458640915c6c4ff956bb` | `python scripts/verify_skill_sync.py`；`git diff --check`（均exit 0） | Skill `PASS/issues=[]`，补丁无格式错误；原始结果附于`final-validation.txt`。 |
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
- 独立Reviewer `fa_t06_review` 对首轮代码SHA及首轮记录提交进行只读复核：路径比较修复和HEAD/CLEAN/ahead=1检查合理；提出交付前需增加DIRTY worktree验收、调用后直接核对链接分支，并更正测试环境安装方式及 `progress recover` 的字段来源说明。主Agent按意见补齐并重新验证。
- 第二轮补充：同一临时Git夹具在首次clean恢复后于链接worktree创建未提交、带空格路径的文件，再次调用`progress.recover`；断言返回`DIRTY`、dirty_paths精确、文件内容/链接分支/HEAD/Git状态不变，且主worktree状态未变。最终提交`026a25fdd9dd87813ddb458640915c6c4ff956bb`的定向用例、进度模块和全量套件均通过，实际结果见`final-validation.txt`。
- 修正报告的验收入口：ahead/upstream信息来自`progress.recover`的`mainline_integration`数据；并准确说明环境中安装的是仓库构建wheel，而`PYTHONPATH=src`使测试导入工作树源码。
- 独立Reviewer `fa_t06_review` 最终复核实现提交`026a25fdd9dd87813ddb458640915c6c4ff956bb`：此前测试阻断已关闭，路径别名、clean/dirty状态、dirty路径与内容、两个worktree恢复后分支/HEAD/Git状态及ahead=1均得到覆盖；独立定向复跑exit 0、1 passed，差异格式检查exit 0。Reviewer指出状态路径字段应写为`mainline_integration.branches`，摘要另见`remote_sync.branch_sync`；任务文档现已更正。该复核结论不等同于GitHub账户正式审批。
- 最终验证命令组合器在所有测试已经分别退出0后，因末尾Shell条件表达式少一个空格而自身退出2；捕获的逐命令退出值均为0。随后独立用Python校验5项退出记录和重新运行`git diff --check`均退出0。该脚本语法失误不属于测试结果，记录于本段，不覆盖或伪装。

## 实现边界与闭环状态

本次只改 `tests/test_progress.py` 的Worktree测试；不改 `src/maef`，不改Schema、Skill、UIM或用户配置。MAEF自身REQ-001仍 `PROPOSED`；本次只提供FA-T06授权子范围的实现/测试记录。独立Reviewer发现的问题已补齐并通过本地最终测试。最终HEAD尚需独立复审、GitHub CI、主线集成及恢复核验。

## 尚未完成

最终实现SHA `026a25fdd9dd87813ddb458640915c6c4ff956bb` 的本地测试完成；独立Reviewer正在复核该提交，PR最新head CI待完成。满足门禁后按既有授权合并，并在主线保存验证结果、集成状态和恢复检查点。REQ-001仍为 `PROPOSED`；本次闭环试验不等于需求整体验收，也不证明任意ChatGPT新会话自动恢复。
