# MAEF P0 规则加载与普通 Bug 短路径验证

日期：2026-12-06（Asia/Shanghai）

## 基线与范围

- GitHub `main` 基线：`16c30ba06eaa52a9b589fbda7a1ae3bbfcc7c125`，MAEF 0.3.2。
- 功能分支：`codex/p0-skill-loading`；worktree：`/Users/zwd/.codex/worktrees/maef/p0-skill-loading`。
- 用户授权：实施 P0 规则加载优化；不修改宿主安装副本/配置，不实施其他 Backlog，不降低任何质量门禁。
- 本批同时用现有 Issue #74 的回归用例核对短路径可定位性；未修改或关闭 #74。

## 实际改动

- `SKILL.md` 从 29,334 字节缩至 3,427 字节（减少约 88.3%），只保留边界、路由、底线和普通 Bug 入口。
- 规则细节迁移到唯一按需来源：`rule-sources.md`、`task-routing.md`、`requirements.md`、`git-and-quality.md`、`agent-contract.md`、`communication.md`、`maintenance.md`；已有 `startup.md`、`progress.md`、`project-bootstrap.md`、`maef-tools.md`、`learning.md` 按需复用。
- 根 `AGENTS.md` 聚焦 MAEF 仓库专属规则、持续合并授权和 Merge Commit；更新 Skill 默认提示和 `.agents` 角色输入范围；修正工作流链接和一个历史报告中依赖行号的引用。
- MAEF 版本同步到候选 0.3.3；使用现有校验器刷新 `sync.json`，没有增加版本系统或运行时代码。

## 普通 Bug 短路径

最小规则文件：项目 `AGENTS.md`、MAEF `SKILL.md`、`references/task-routing.md`。之后只读当前 Issue/任务与直接相关源码、契约、测试。跨会话/状态冲突时才读当前交接或运行 `maef progress recover --project . --summary`；涉及 PR 时才加载 `git-and-quality.md`。

核心命令：

```sh
git status --short --branch
git rev-parse HEAD
rg -n '<错误信息或符号>' src tests
<项目中直接相关的测试命令>
git diff --check
```

项目强制 CI、适用独立评审、版本门禁及仓库保护始终有效。可以跳过无关历史审计、全量状态/交接历史、全仓搜索、项目初始化、无关 Schema/ADR、未使用的角色规则、无关测试与重复状态提交。

## 效率样本与边界

| 指标 | 审计结果 | 口径限制 |
| --- | --- | --- |
| 主 Skill 文件体积 | 29,334 → 3,427 字节 | 文件字节不是 Token；不能证明宿主每轮实际加载量。 |
| 最小 MAEF 规则集合 | 新版 `AGENTS.md` 1,953 + 主 Skill 3,427 + 路由参考 4,141 字节；合计 9,521 字节 | 不含 Issue、源码、测试等任务上下文；没有同类旧 Bug 的完整读取遥测，不能宣称实际 Token/时间节省。 |
| Issue #74 短路径样本 | 读取 Issue 现状、定位 `src/maef/progress.py` 与对应测试，并运行已有 `test_allowed_paths_do_not_determine_verification_applicability`，1/1 通过 | 用于证明直接代码/测试足以覆盖该问题的核心回归；没有实施 #74 新改动，也不替代其整体验收。 |
| Agent 数量 | 主 Agent 1，子 Agent 0 | 本轮规则和文件范围无并行写入收益；独立评审另行执行。 |
| Token | UNKNOWN | 没有可靠宿主遥测，不按文件大小或消息推算。 |
| 完整交付时间 | UNKNOWN | 本地工具时间跨度不等于 Agent 活跃时间；不与 PR #69 等不同窗口样本作因果比较。 |

## 宿主副本扫描

使用 `scripts/verify_skill_sync.py --distribution-audit` 只读扫描用户级 Skills 和 `created-by-me-remote` 插件缓存：发现两个 MAEF 副本，分别声明 0.3.0 和 0.2.3。0.2.3 的 `references/progress.md` 摘要与 0.3.0 不同；两者均为旧于本批候选 0.3.3 的副本，诊断标签包含 `DUPLICATE`、`CONFLICT`、`STALE`。文件 presence 是已观察事实；安装状态、注册、启用、宿主发现及实际加载/优先级均 UNKNOWN。

本轮未修改/安装/禁用/删除宿主副本，也未启动新的 Desktop 会话，因此无法宣称冲突已解决或新版已被 CLI/Desktop 实际加载。需要宿主正式更新后再分别验证安装、发现和加载。

## 实际验证

| 命令 | 退出码 | 结果 |
| --- | ---: | --- |
| `python3.11 scripts/verify_skill_sync.py --refresh --review-note ...` | 0 | 已按现有工具刷新发行清单；它只同步摘要，不替代语义评审。 |
| `python3.11 scripts/verify_skill_sync.py` | 0 | PASS，框架版本 0.3.3。 |
| `python3.11 -m unittest discover -s tests -p test_skill_sync.py -v` | 0 | 25 项通过，含新路由/规则来源断言。 |
| `python3.11 -m unittest discover -s tests -p test_skill_plugin_package.py -v` | 0 | 4 项通过，覆盖 Skill/Plugin 包内容来源及覆盖保护。 |
| `env PYTHONPATH=src python3.11 -m unittest discover -s tests -p test_progress.py -k test_allowed_paths_do_not_determine_verification_applicability -v` | 0 | Issue #74 核心回归 1 项通过。 |
| `env PYTHONPATH=src python3.11 -m maef --version` | 0 | `maef 0.3.3`。这是源码入口检查，不是 CLI Skill 宿主加载证明。 |
| 相对 Markdown 链接只读扫描 | 0（修复后） | 检查 19 个规则/角色文件，0 个坏链；首轮发现 5 处移动后的相对链接错误，已修正并复验。 |
| `git diff --check` | 0 | 通过。 |

未在本地重复完整 MAEF 测试套件；PR 的全部必需 CI、最终独立评审和主线集成尚待真实 GitHub 结果，不以本表代替。

## 下一步与限制

本报告保存源规则、实际扫描和本地命令结果，不复制会随 PR head 变化的评审、CI 和合并状态；这些实时事实由 `codex/p0-skill-loading` 对应的 GitHub PR/Actions 提供。PR 创建后先对精确 head 做独立审查，最终 head 必需检查通过并按 MAEF 规则使用 Merge Commit；新会话须查询 GitHub 当前状态，不能从本报告推断 PR 尚未创建或已合并。宿主安装/实际加载冲突留给使用官方管理机制的独立操作，本 P0 不改 Desktop 或用户配置。
