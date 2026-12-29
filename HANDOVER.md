## 当前恢复入口
<!-- maef:current -->

规则体系复审以 main/merge commit `eaf1a54e61e974daee9f03f11d9e6afab2a37be5` 为基线，分支 `audit/rule-system-2026-12` 已基于该提交 rebase。PR #163 已合并；其最新 CI 的 Docs 与 Python 3.11/3.12/3.13 全通过。当前本地工作包含 #164 的对账和复审修改，推送前需完成验证、独立评审后更新同一 PR #164，保持 Draft/Open。

下一步完成 PR #163/#164 合并后文档体系复审，重算 0.5.19 manifests，验证全仓链接、Skill 包、全量测试与七类任务加载，并让独立 Reviewer 检查最终 head。PR #164 不合并。当前 Skill 在仓库可见，宿主发现/加载证据 UNKNOWN。历史交接参见 [归档副本](historical/recovery/HANDOVER.md)，历史项目状态参见 [归档副本](historical/recovery/PROJECT_STATUS.md)。
