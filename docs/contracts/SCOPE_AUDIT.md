# 只读项目范围审计（第二批 H2-C16）

本命令是历史 policy gate 的受维护适配，不是可信审批、质量验收或执行器。

```bash
maef project scope-audit --path '/absolute/project with spaces' \
  --base BASE --head HEAD --task-id TASK-001
```

四项输入必须显式提供；`--task-id` 恰好一次，值匹配 `TASK-[0-9]{3,}`。项目必须是已有非裸 Git 工作树根目录（也支持 Git worktree）；不要求初始化 MAEF。缺少输入、任务重复选择等返回 JSON ERROR。未知选项等 CLI 语法错误遵循 argparse 的 stderr/退出码2约定。

## 固定比较语义与来源

1. 在指定仓库分别将 base/head 解析成确定的 commit SHA（支持引用、标签；拒绝不存在的提交/非 commit 对象）。后续命令仅使用 SHA，不再解析可移动引用。
2. 求所有 merge-base，只有恰好一个共同祖先才继续；无共同祖先或多个 merge-base 返回 ERROR，不能降级为任意比较。
3. **任务定义只读 base SHA 的 `tasks/approved/TASK-NNN.json` blob**，不是工作树、head 或 merge-base 的任务文件。记录该 base SHA、路径及原始字节 SHA-256。
4. 比较 **merge-base(base,head)..head** 的已提交树（等价唯一 merge-base 下的三点比较）。base 并行推进的修改不混入实际检查范围；base 上新增/修改的任务定义仍是本次显式选择的依据。`base` 的选择可信度由调用方负责，本命令不验证其受保护分支身份或批准来源。
5. `git diff --no-ext-diff --no-textconv --no-renames --ignore-submodules=none --name-status -z`。重命名故意分解为旧路径 D 与新路径 A，两端均检查；删除路径、模式/类型/gitlink 修改同样检查。只比较最终树差异，提交间新增后再删除等净零变更不在范围内。

任务最小输入沿用 policy starter，不改动当前数据库 Task 契约：

```json
{
  "id": "TASK-001",
  "status": "approved",
  "category": "implementation",
  "allowed_paths": ["src/*", "tests/*"],
  "acceptance_criteria": ["由实际项目提供的验收条件"]
}
```

示例只演示格式，不构成任务批准。必须有匹配 id、implementation/governance 类别、非空字符串验收条件列表和非空 allowed_paths；拒绝重复 JSON 字段、绝对模式、`..` 路径段、NUL。status 非 approved 返回 BLOCK；字段非法、任务不存在/无法读取返回 ERROR。额外字段不参与判定。

路径模式沿用 Python `fnmatch.fnmatchcase`：大小写敏感，`*` **可以跨越 `/`**，没有 gitignore 否定规则或 globstar 的特殊语义。例如 `src/*` 同时允许 `src/a.py` 和 `src/nested/a.py`；不验证代码语义或验收条件内容。

治理路径沿用历史清单：`AGENTS.md`、`.codex/`、`.github/`、`docs/POLICY.md`、`docs/architecture.md`、`policy/`、`scripts/policy_gate.py`、`tasks/approved/`、`contract_tests/`。目录条目匹配前缀；文件条目只匹配精确文件，修正原实现对 AGENTS.md.example 等前缀的误判。修改治理路径必须同时符合 allowed_paths 且任务 category=governance。本清单不是所有项目通用的完整治理资产列表；不自动推断新增核心/契约路径，也不部署 GitHub 必需检查。

## 输出与退出码

stdout 为单个 JSON 对象（schema_version=1），不写项目内报告：

- `status` / `exit_code`：PASS/0、BLOCK/1、ERROR/2。
- `requested`：显式输入；`project`：解析后的根路径。
- `base_sha`、`head_sha`、`merge_base_sha`、`comparison`、`checked_range`、`rename_detection`：可复现比较依据。
- `task_id`、`category`、`allowed_paths`、`task_source.{commit_sha,path,sha256}`：实际读取的基线依据。
- `changes`：按路径排序的 `{change,path}`；`out_of_scope`、`governance_paths`；`issues`：稳定 code 和诊断 message。
- `notice`：PASS 仅表示指定已提交路径符合指定任务范围，不证明基线可信、人审、测试或业务验收。

ERROR 中尚未计算的字段省略；不把错误伪造成空范围 PASS。BLOCK 原因包含 TASK_NOT_APPROVED、NO_CHANGES、OUT_OF_SCOPE、GOVERNANCE_REQUIRED；ERROR 包含 INPUT_REQUIRED、TASK_SELECTION、PROJECT_ROOT_REQUIRED、INVALID_REF、NO_COMMON_ANCESTOR、AMBIGUOUS_MERGE_BASE、TASK_UNAVAILABLE、TASK_INVALID、GIT_UNAVAILABLE、GIT_READ_FAILED、DIFF_INVALID、UNSUPPORTED_ENCODING_OR_INPUT。消息可随 Git 版本变化，消费者依赖 code。不能确定读取结果或路径编码不是 UTF-8 时失败关闭。相同 SHA、任务 blob 和工具版本下，语义结果相同（没有时间戳或运行 ID）；不持久化运行状态，不支持续跑，重复执行完整只读计算即可。

## 只读边界与限制

只使用 rev-parse、merge-base、cat-file、diff；不调用项目命令、模型、checkout/init/status、hooks，不导入历史包或建立 Store/数据库，不更改工作树、索引、引用或配置。未提交/未跟踪文件不参与审计。禁用 fsmonitor、hooks、外部 diff/textconv、可选锁、replace/grafts、懒获取和交互；剥离继承的 GIT_* 重定向与注入配置；不初始化子模块或读取其工作树以执行命令。

允许读取本地 Git 配置及对象库；这不是 OS 沙盒或恶意 Git 可执行文件的安全认证。要求调用方提供可读取、对象完整的仓库与可信 Git 程序；浅克隆/缺失对象无法得到唯一共同祖先时不得宣称通过。Git 读取错误和超时返回 ERROR。未验证并发对象删除/垃圾回收与跨平台所有 Git 版本；文件系统并发修改不由本命令锁定。SHA 钉住提交，不证明组织授权。治理类型 approved 字符串仍不能证明签名或人审。

## 验收与对应测试

`python -m unittest discover -s tests -p test_scope_audit.py -v` 使用含空格路径的临时 Git 仓库，覆盖合法范围、缺失/重复/非法选择、任务不存在/未批准、head 自批与扩范围、越界/治理、删除与重命名两端、错误引用/不存在提交/无共同祖先/多个 merge-base、分叉基线、无变化、无效 JSON 任务、重复字段、gitlink 被本地配置隐藏、标签解析和 CLI 0/1/2。

只读用例对含脏文件/未跟踪文件/危险 fsmonitor、diff/textconv、hook 配置的完整目录（含 .git）比较前后内容、模式和 mtime，确认无 hook 标记或 .maef；该用例是实际可验证边界，不等于生产安全认证。核心旧15项需独立保持通过，历史原件校验和默认发现检查仍必须通过。
