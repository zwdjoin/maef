# 历史资产核对（2026-11-28，只读）

本轮未向 MAEF 复制历史实现、未安装历史 wheel、未执行历史测试、未修改 UIM 或历史目录。

| 资产 | 本轮核对事实 | 复用前提 |
|---|---|---|
| /Users/zwd/Downloads/maef_core_p2_5 | pyproject 声明 maef-core 0.2.5、Python >=3.11；存在 ARCHITECTURE_P1/P2/P2_5、Core/P2/Bridge 测试与 JSON Schema | 先隔离重跑；不能视为当前 main 的祖先或已合入 |
| maef/coordinator.py、runners.py | 存在 Coordinator.sync/plan/schedule/dispatch、GitWorkspace、FakeRunner、CodexCLIRunner | 对比任务契约、权限、worktree、结果及恢复语义 |
| maef/governance.py | 存在外部 TrustStore、Ed25519 签名验证、ApprovalVerifier、需求修订/封存基线/任务摘要校验 | 信任根与人类审批授权必须明确；禁止引入私钥 |
| maef/quality.py | 存在 QualityGate、candidate/run/accept 与独立验收摘要 | 隔离复测后评审迁移；不能称当前版本已具备 |
| maef/session_bridge.py | 存在 SessionBridge、会话心跳、消息流、游标/ack、handoff/export_status | 对比知识归档、状态导出和 SQLite 迁移，不重写同类机制 |
| /Users/zwd/Downloads/maef_core-0.2.5-py3-none-any.whl | SHA256 fb50e79d645de1234d979134993d260cca52d290abad85d95d9dd9c3da9bda9e | 有资产摘要不等于可信正式发布来源 |
| /Users/zwd/Downloads/maef-codex-native-zh-v2.1/skill/maef | 已阅读 Skill 描述及规则；包含复杂度/委派/持久化/质量/worktree 参考与模板 | 原生协作提示词包，不等同 Python 框架；未安装或激活该 Skill |
| /Users/zwd/.codex/skills | 本轮文件清单未发现已安装 maef Skill | 尚未全面核查其他安装根和运行时注册，不宣称全局不存在 |
| UIM engineering/reports/MAEF_COMPATIBILITY.md | 历史报告记载 Core/P2/Bridge 先 48 pass+1 fail，补 PATH 后单项 pass；contracts 26 pass | 属于历史证据，不能计入本轮当前仓库测试数 |
| UIM engineering/framework.lock.yaml、maef_adapter.yaml | 已只读核对，旧 YAML 接口与本原型候选 JSON 不相同 | 项目负责人审批映射和来源后才升级 |

历史报告还记录：真实 UIM load_project 被 `.multiagent/project.yaml` 缺失阻断；Runner probe 不证明 sandbox_attested；正式来源、信任根和映射尚未批准。该报告是历史现场的陈述，本轮未重新验证 UIM 现状。

限定搜索：当前项目、Downloads（最多四层）及相邻工程目录未找到 `MAEF_UIM_双项目实施指南.md`；P1/P2 在 P2.5 包内有文档/实现痕迹，未找到可独立验证来源的 P1/P2 发布 Git 历史。下一阶段先建立代码与契约差异表及来源证明，再提交候选 ADR 决定迁移方向。

## HIST-001 后续核验索引

以上为接管阶段记录。2026-11-28 HIST-001 已在独立评审分支重新验证：当前15项、历史49项、contracts26项通过；但探针发现状态治理及知识恢复缺口。最新结论以 docs/research/HIST-001-历史能力复用评审.md、17项矩阵及 quality/reports/HIST-001/ 为准；迁移和ADR仍待批准，历史资产未被覆盖。
