# Skill合入main及同步维护验收

日期2026-11-29，用户授权本批Skill能力合main、以后框架/Skill同步维护、保持原有能力。
目标main基线57f7e6ef698f7270213d23fa2ad5e35651da23d4；整合技能分支78f23fd；本批新增同步实现457e579de3a3f7ffe5ce2315d3e6a4b24e88b4e2。

## 实现与兼容性

保留MAEF src/maef全部原内容、22个参考Schema、7个部署资源、历史原件、原CLI/版本/任务状态语义。新增维护Skill作为框架能力，不替换原有知识、部署、范围检查、参考契约或任务功能。不启用scheduler/runner/Bridge、数据库迁移、发布或全局安装。

canonical skills/maef-native-development只有一份源码；pyproject data-files随wheel交付至安装前缀share/maef/skills/maef-native-development。不修改原package-data。安装包升级会更新该环境内交付的Skill，不自动覆盖用户或消费项目此前复制到其他位置的Skill，也不声称已被Codex宿主自动发现。

同步工具由原生Agent /root/skill_sync_guard独占scripts/verify_skill_sync.py及tests/test_skill_sync.py实现，主Agent负责包装/CI/约定，避免并行覆盖。默认只读核对运行代码/资源/契约/版本及Skill摘要集合，CI不refresh。变化须复核相关说明与测试，然后显式refresh并记review-note；该文字不认证身份或语义批准。wheel校验比较完整Skill文件集合和字节，包括同步记录，并拒绝遗漏/重复/多余/篡改。

## 本轮实际验证

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 /private/tmp/maef-contracts-py311/bin/python -m pytest -q tests`：128 passed、28 subtests passed，exit0。原120项保留，新增8项同步反例/CLI/只读/包装测试。输出maintained.*。
- 默认同步及真实wheel校验PASS（sync-wheel.json）；显式refresh使用了非空复核说明，CI仅默认检查。
- `python -m pip wheel --no-deps --no-build-isolation . --wheel-dir /private/tmp/maef-skill-main-wheels`成功，wheel-build.*；只在临时目录构建，没有发布。
- wheel在新/tmp venv安装，源码目录外原verify_distribution.py --mode wheel完整PASS。原22个Schema、7个部署资源、CLI及实际deploy/upgrade/recover/clean/handover/contract流程保留。原始JSON为wheel-outside-source.stdout。
- installed-skill.json：安装环境share目录中全部6个Skill文件与源码逐字一致，无用户全局配置变化。
- 历史原件完整性PASS_ORIGINALS_AND_BOUNDARIES（history.json），Skill结构校验通过。

wheel安装警告仅为受限用户缓存不可写而禁用缓存，构建与安装均exit0，原输出保留。没有删除断言/降低门禁或以历史测试数冒充本轮执行。

## 后续维护入口

AGENTS、README、docs/contracts/SKILL_SYNC.md及Skill references/maef-tools.md明确同步流程和原有能力边界。此同步检查是可审查交付一致性，不能自动理解所有语义；还需独立评审。测试/报告的正常更新不强迫改Skill正文，无相关语义变化可明确记录已复核的理由。UIM门禁/范围/审批状态不改变。
