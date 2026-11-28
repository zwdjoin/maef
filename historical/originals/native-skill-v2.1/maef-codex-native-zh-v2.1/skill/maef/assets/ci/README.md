# 可选 CI 质量门禁示例

**默认不安装到项目。** 仅在仓库使用 GitHub Actions 且用户或项目明确需要时，从 `github-actions-optional.yml` 复制到 `.github/workflows/maef-quality.yml`，再改造为该仓库的真实构建/测试流程。

1. 必须替换占位 `exit 1` 为项目真实的测试命令；否则持续失败是预期行为。
2. 合并前手动确认一次失败、一次成功场景，并检查 Pull Request 上真实的 CI 结果。
3. 需要强制拒绝合并时，由有权限的管理员将相应 workflow job 配置为分支保护 Required Check。
4. 工作流只是在 PR 上自动运行命令，不能替代安全审核、硬件验证、可信人工审批。
5. 不使用 GitHub Actions 的项目，依照 `references/quality-gates-and-metrics.md` 把同等命令接入现有 CI，不复制此文件。
