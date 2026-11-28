# ADR-HIST-001-06：原生子Agent与CodexRunner职责

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

Skill强调宿主原生委派，历史Coordinator通过CLI启动一次任务；两个入口易双重调度。

## 候选决定

宿主负责原生子Agent组织，执行域负责租约/证据/治理；Runner仅适配显式授权的有界外部任务，不构造子Agent循环。每任务只有一个领取入口。

## 备选方案与理由

完全删除Runner失去可测试执行适配；后台嵌套CLI编排与原生模式冲突；均不采用。

## 影响与风险

原生角色加载需实际探针；worktree和TOML只读说明不构成权限隔离；probe不提供sandbox attestation。

## 验收与待确认

原生角色加载实证；不双领；scope越权拒绝；真实运行权限和结果路径验证后才标兼容。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-11/12/13；runners.py；Native references/delegation.md。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
