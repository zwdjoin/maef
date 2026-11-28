# Codex 多 Agent 质量治理配置包（中文版）

> **定位**：可复制到现有 Git 仓库的参考模板，而不是已经部署的生产级策略引擎。
> **版本**：v1.1 中文版。说明文档、Agent 提示词、工作流注释及测试消息已中文化；Codex/GitHub/Python 要求的字段名和文件名保留英文。

## 1. 设计目标

- **主 Agent（coordinator）只协调**：需求、设计、开发、测试、评审由独立角色处理；不能替人工批准，也不直接修改业务代码。
- **L1 必须强制执行**：依靠受保护需求基线、CI、分支规则及实际权限；违反规则就阻止合并。
- **L2 建议遵守**：最小修改、复用、边界测试等通过 Agent 自检和评审管理；合理例外需说明原因。
- **L3 必须人工决策**：架构、公共 API、生产依赖、内核/SELinux、生产操作等变更须由指定人员批准。
- **任何测试结果都必须真实**：不允许把 Agent 的口头声称当作可执行验证证据。

## 2. 文件说明

| 路径 | 作用 |
|---|---|
| `AGENTS.md` | 项目共同遵守的中文总规范（轻量索引） |
| `.codex/config.toml` | Codex 沙箱、审批模式、并发配置 |
| `.codex/agents/*.toml` | 六个中文版 Agent 角色配置 |
| `docs/POLICY.md` | L1/L2/L3 细则与权限边界 |
| `docs/architecture.md` | 项目架构约束模板（须按真实项目填写） |
| `docs/工作流程示例.md` | 从需求审批到 PR 合并的全过程示例 |
| `tasks/approved/TASK-001.json` | **未批准**的中文示例任务基线 |
| `scripts/policy_gate.py` | 使用受保护基线验证任务范围的脚本 |
| `.github/workflows/quality-gate.yml` | PR 自动检查示例 |
| `.github/CODEOWNERS` | 需要人工审核的目录映射示例 |
| `.github/pull_request_template.md` | 中文 PR 表单 |
| `policy_tests/`、`tests/`、`contract_tests/` | 规则、单元与行为契约测试示例 |

## 3. 接入已有仓库（建议依次操作）

**前置条件**：已安装 Python 3.11+、Git；使用支持项目级自定义 Agent 的 Codex 客户端，目标仓库使用 GitHub Actions。若使用 GitLab 等其他 CI，请转换门禁配置。

1. 复制 `AGENTS.md`、`.codex/`、`docs/`、`scripts/policy_gate.py`、`tasks/approved/`、`.github/` 以及适用的测试目录到真实仓库；保留原有业务代码及项目测试，不要用示例的 `src/` 覆盖代码。
2. 将 `docs/architecture.md` 中的模块、SDK、Kernel、受保护接口及真实测试命令替换为项目实际约束。嵌入式项目建议写明主机测试、编译、目标机验证的差别。
3. 将 `.github/CODEOWNERS` 中的 `@YOUR_ORG/...` 替换为真实的 GitHub 用户或团队；按团队组织结构分配需求、测试、架构和代码 Owner。
4. **通过人工审核的初始化管理 PR** 把第一版规则和校验器合入受保护主分支。此步骤属于引导阶段；在还没有可信基线时，不能声称范围门禁已经生效。
5. 在 GitHub 的 Rulesets / Branch Protection 中，启用：禁止直接写主分支、要求 PR、要求人工审核和 Code Owner 审核、要求状态检查 `scope-gate` 与 `unit-tests`、新提交使旧审批失效；按项目需要限制绕过权限。仅上传 YAML/CODEOWNERS 不会自动启用保护。
6. 在 `tasks/approved/TASK-NNN.json` 新建任务，正确填写目标、验收标准、风险、`allowed_paths` 和分类。任务必须**先经人审查并合入受保护基线**，之后才能提交具体实现 PR。不要在同一 PR 中同时提交任务批准和实现代码。
7. 根据真实项目替换 `.github/workflows/quality-gate.yml` 的测试命令，并确保 `unit-tests` 能执行需要的编译、单元测试与契约验证。需要硬件验证时另设可信验证流程。
8. 从**受信任的项目根目录**启动 Codex，交由 Coordinator 调度。各 Agent 的角色只是工作约定；强隔离需要独立工作区、受限权限或独立执行器。
9. 代码开发通过 PR 合并；任务交付后在受信任的任务系统或质量数据存储中记录验收、返工、发布和回归事件，供四项指标使用。

## 4. 本地验证命令

在项目根目录执行：

```bash
python3 -m unittest discover -s policy_tests -v
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s contract_tests -v
```

也可进行 TOML/JSON 基础语法检查（Python 3.11+）：

```bash
python3 - <<'PYCODE'
import json, tomllib
from pathlib import Path
for f in Path('.codex').rglob('*.toml'):
    tomllib.loads(f.read_text(encoding='utf-8'))
for f in Path('tasks').rglob('*.json'):
    json.loads(f.read_text(encoding='utf-8'))
print('TOML 与 JSON 语法检查通过')
PYCODE
```

## 5. 在 Codex 中发起任务

可复制以下中文指令给 Codex：

> 请作为 coordinator 处理 TASK-NNN。主 Agent 只能协调，不得修改业务代码。按 requirements → designer → developer → tester + reviewer 的顺序安排工作；测试与评审须独立读取受保护的任务需求和实际 Diff。任何需要人工决策的变更请停在 WAITING_APPROVAL，不得自行批准。请在最终报告给出 Task-ID、实际修改文件、测试命令/退出码、CI 状态、未验证项和剩余风险。

**注意**：`TASK-001.json` 刻意设置为 `draft`，不能直接用于通过合并检查；你需要通过真实的人工审批，把状态改成 `approved` 并先合入受保护主分支。

## 6. 安全与能力边界

- `AGENTS.md`、TOML 中的“禁止修改”属于**模型指令**，不是操作系统权限限制。子 Agent 继承主会话的沙箱和审批设置；如需强制只读，应使用独立权限/工作区。
- 本例 `policy_gate.py` **只能机械检查 Git 路径和任务基线状态**，不能自动判断行为是否真的符合需求；必须结合人工 Review 和真实验收测试。
- CI 示例的 `unit-tests` 在不可信 PR 的代码上执行，**不可向此任务暴露密钥、生产数据或敏感网络访问**；高安全环境应把门禁脚本放到独立受保护仓库或固定版本可信 Action 中。
- 人工批准要以 GitHub 平台的实际审核记录为准，而不是 Agent 写出的“已批准”字样。任务 JSON 的 `status: approved` 只有经受保护主分支的实际治理流程合入后才有意义。
- `scope-gate` 成功只表示**路径范围**被批准，不表示代码或需求质量已得到保证。
- 为方便演示，本包提供简单 Python 单测。迁入真实项目时必须替换为本项目实际的 build/test/验收命令，不可依赖示例测试作为生产门禁。

## 7. 四项质量指标（日志需另行落地）

| 指标 | 示例事件 | 采集原则 |
|---|---|---|
| 需求偏离率 | `first_reviewed`、`requirement_deviation_confirmed` | 首次独立评审，不能修正后抹去偏离 |
| 返工率 | `first_submitted`、`rework_confirmed` | 排除正式新增需求，观察窗建议 14 天 |
| 回归问题率 | `released`、`regression_confirmed` | 真实发布或集成之后计时，建议观察窗 30 天 |
| 完整交付时间 | `ready_for_development`、`accepted` | 实际起止时间，建议同时查看 P50/P90 |

建议事件至少包含：`task_id`、`event_id`、`timestamp_utc`、`actor_type`、`source_url`、`event_type`、`baseline_revision`、`pr_sha`、`stage`、`result`、`reason`。指标本身尚未在本包中实现自动收集与汇总；本包实现的是执行约束的起点。

## 8. 对应文档

- Codex 子 Agent 配置：https://developers.openai.com/codex/multi-agent/
- Codex 基础配置：https://developers.openai.com/codex/config-basic/
- GitHub 受保护分支与规则：https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository
