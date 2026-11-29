# MAEF 文件协作 MVP 首轮验证

日期：2026-11-29，macOS ARM64。验证维护代码准确基线：6fc5d1810f4142b6af5d198e53854976cb07b6d7。

结论：现有文件协作MVP在隔离合成项目中通过。真实CLI完成边车部署、项目入口保护、任务范围检查、跨进程交接恢复及缺失文件阻断；样例测试真实先失败再修复通过。维护层全量120项及20个subtests通过；历史原件检查通过。

## 直接复跑

在本验证分支根目录运行具备Python 3.11+的环境：`python scripts/validate_mvp.py`。无需模型凭据、GitHub连接、数据库或安装项目包；脚本用PYTHONPATH读取本工作区src，通过独立CLI进程执行。Git须可用。脚本创建新的临时合成Git项目，保留原始目录供查看，输出quality/reports/MVP-VALIDATION-001/smoke.json。重跑会替换该报告，建议在独立worktree执行并保留旧证据。

本次合成项目位置与base/实现/负向提交SHA详见smoke.json。任务定义approved字段仅是范围检查夹具，不代表MAEF认证了真实任务审批；样例修复由验证脚本确定性写入，不是自主模型开发或独立Reviewer加载测试。当前Codex会话启动了真实命令，但没有创建另一个模型会话。

## 实测场景

1. 已有AGENTS/config下部署project-sidecar，原入口逐字不变，审计CLEAN。
2. 规范化名称的两项样例测试先出现真实失败，再修复代码、提交并重跑通过；失败输出保留。
3. 指定base任务和实现head，scope-audit为PASS；再提交范围外文件，明确BLOCK。
4. 显式创建交接，新CLI进程recover读回准确实现SHA，后续审计CLEAN。
5. 删除受管模板后计划MISSING_MANAGED，apply退出2，其他.maef文件和锁摘要前后一致。
6. 合成项目无sqlite/db，未触碰UIM、现有数据库、全局配置或生产工程。

## 全量验证及真实失败

RUNS.json记录命令、环境、退出码与输出位置。首轮基础环境缺PyYAML等contracts extras，85通过、35项setup错误；第二个环境没有pytest而失败。两次原始输出保留，未删测试或改断言。选择已具备完整依赖的maef-contracts-py311环境后全量120通过、20 subtests通过。此为环境修正，没有安装新依赖或改变产品代码。

## 当前可用边界

文件协作/范围检查/交接可用于已批准范围的原生Codex工作；这不是全自主研发闭环验收。DL-01代码尚不存在，ReviewEnvelope/风险门禁/reducer及AT01～16未因本次测试实现或验收。ADR五项保持PROPOSED；独立评审宿主、可信批准、调度/额度/自动修复/合并仍未接入或验证。已知DEP-FIX和普通引用受控更新缺口仍OPEN。严禁将合成夹具PASS转为UIM M0或产品放行。

下一项实际工作可以选用一个获批的小任务试用该流程；若目标是自主评审/修复循环，则另进入DL-01限定离线实施，再做其专项验收，不将其描述为本轮已完成。
