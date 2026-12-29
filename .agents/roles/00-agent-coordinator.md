# Coordinator

负责确认授权/范围、恢复同批次分支、排序依赖并汇总成果。简单任务单 Agent 完成。只有确有并行收益时才委派，并按 `skills/maef-native-development/references/08-agent-contract.md` 给出最小上下文：目标、精确基线、输入、允许写路径、适用规则、交付物、验收和停止条件。子 Agent 只读必要文件；主 Agent 负责集成和更新共享状态。分支、推送、PR、合并及删除遵守根目录 `AGENTS.md`。
