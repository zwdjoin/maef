# UIM MVP最小使用说明

固定版本：maef-core 0.1.0 + Git `db21bb9dba19f602908c9c6dd04ec6fe302a1a99`。这是已合入main且CI成功的运行快照，不是新发布tag/生产批准；v0.1.0原标签不移动。本说明及策略更新随后通过文档PR管理，不等待它合并即可按用户新策略工作。

## 一次性准备

在独立目录检出固定提交，以Python>=3.11建立项目专用venv并从该checkout安装；不能仅按0.1.0包名安装后假定是此提交。

```sh
git clone git@github.com:zwdjoin/maef.git /tmp/maef-uim-fixed
git -C /tmp/maef-uim-fixed checkout --detach db21bb9dba19f602908c9c6dd04ec6fe302a1a99
python3.11 -m venv /tmp/maef-uim-env
/tmp/maef-uim-env/bin/python -m pip install /tmp/maef-uim-fixed
/tmp/maef-uim-env/bin/maef --version
/tmp/maef-uim-env/bin/maef progress --help
```

基础安装可用原生协作资料、progress和通用候选证据API；contract validate另外需要`pip install '/tmp/maef-uim-fixed[contracts]'`，不默认要求。所有命令用完整环境路径；旧venv可能仍是早期0.1.0，先核对`python -c 'import maef; print(maef.__file__)'`及安装来源。源码Skill入口为固定checkout的skills/maef-native-development/SKILL.md；让Agent显式读取即可，不必安装全局Skill或改宿主配置。wheel也携带share/maef/skills资料；存在不证明自动加载。

## 每个任务的最小闭环

1. 只核对UIM最新交接、当前授权/任务、直接契约和Git状态；不重复读历史台账。选择有效范围内任务，明确允许路径与验收命令。
2. 在UIM独立worktree工作；主Agent协调，任务确有独立模块或测试收益才委派原生子Agent，保留单Agent回退。原生实例不提供凭据隔离。
3. 在UIM记录一份工作日志：任务/批准来源、实现SHA、命令/退出码、证据位置、阻塞和下一步。已有progress账本则`maef progress recover --project UIM_WORKTREE`只读恢复；没有则沿用现有交接，不强制初始化或构造空任务。确需启用账本按PROJECT_PROGRESS契约显式init/record，不更改正式任务状态。
4. 运行受影响构建/测试；普通低风险修改使用简短审查，跨模块/接口/安全变化才增加专项独评。保留失败原输出和修复结果；同一准确SHA记录不重复归档多份。
5. 提交/PR/合并遵守项目授权，下一会话从日志或progress恢复。scope-audit/candidate_evidence按任务需要调用，PASS不是人审、身份认证或业务验收。

## 暂不需要的框架工作

不用先部署sidecar、迁库、激活scheduler/Runner/Bridge、启用GitHub自动合并或恢复全历史。已有AGENTS/config不自动覆盖。引用复核已有reference-review，但只在实际部署引用漂移时使用，未部署项目不制造锁。没有真实项目阻断就不主动扩展工具。

## 已知限制及停止边界

- UIM有效规则仍可能要求正式scheduler/lease/fencing；只能在明确获批局部例外下使用原生文件协作，不伪造token。旧S1组件批准不能自动续期或扩展至CLI。
- UIM PR6（候选契约/门禁）及PR1（旧试用）查询仍开放；本说明不批准它们。CR-M0-006分层方案仍待批；M0/M1和freeze-readiness按原规则执行。
- progress是项目自有描述账本，不是任务数据库或批准引擎；reviewer/actor/approved字段不认证身份。
- 历史完整调度、可信审批和生产级恢复未验收，不作为一般MVP使用前提。部署首journal/交接双写已有风险，避免非必要apply/升级，若实际阻断再小范围修复。

## 跨会话恢复入口

在UIM仓库任一worktree执行：

```sh
maef progress recover --project /path/to/uim
```

它会只读检查当前工作区、所有已登记worktree、本地开发分支、未推送提交、缓存的远程跟踪分支、progress账本、最新交接和测试证据对应的实现提交。结果分列实际开发、远程同步、主线集成和正式验收。没有账本也能恢复Git线索；此时不可据此开工或宣称验收。缓存分支不是实时远程状态；需要查询GitHub PR时，在有网络及`gh`授权的环境显式添加`--remote`。远程不可达会标记未知，不影响本地检查。其他设备上从未同步的成果无法自动发现。

先核对输出给出的分支、提交、worktree路径和交接原文，再按UIM有效授权继续。已完成但未合并的功能先恢复、复核和集成，不重复实现；推送不改变产品验收状态。会话交接需写分支、提交、工作目录、验证命令/结果、授权来源及未推送重要成果。

MAEF源码仓库的验证入口：`PYTHONPATH=src python -m maef progress recover --project /path/to/uim`。这是只读恢复核对，不代表UIM产品任务授权、开发完成或正式验收。
- 本次不更改UIM工程锁、adapter、产品、状态、规则；固定快照供隔离使用，不等UIM已正式升级。

下一项由UIM当前授权决定：优先现有产品批次的任务；若没有有效产品授权，先做允许的已有组件证据/恢复核对，并集中申请具体批次，不回到框架全量建设。
