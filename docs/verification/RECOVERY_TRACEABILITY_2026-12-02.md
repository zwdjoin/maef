# 恢复、Skill 来源与需求追溯验证

验证基线为 MAEF `23f66cc5b00673fe2b599371ba36e5632fa05cc5` 和 UIM `b2dd37a3d66dbc7c9e86e7e636d79d4d805b880d`。UIM checkout 为 `work` / `7fa561e`。项目目录、Git 引用及产品门禁用于只读取证。

| 缺陷与原始复现 | 修复后实际结果 |
|---|---|
| 精确基线执行 `progress recover --project /workspace/uim --remote`，有实时 PR 数据，`live_remote_refs_checked=false`，缓存引用仅一条 `origin/main`。 | 返回 origin 的 27 条实时分支，临时对象补齐后 `object_status=AVAILABLE`。登记 worktree 与当前 HEAD 仍从原项目读取。可访问的分支、缓存引用及其他设备未知状态分别报告。 |
| 双桥分支 `1cab86d` 在交接中标为未集成。其 SHA 并非主线祖先，`git diff --quiet 7fa561e 1cab86d` 返回 0。 | PR #26 的合并提交 `7fa561e` 确在实时主线，`merge_tree_matches_head=true`，分支为 `MERGED_PULL_REQUEST`。#27 分支与当前主线整树等价。恢复结果不再将这两条分支列为待开发成果。 |
| 同日历史章节「休眠协调与路由寿命实验」曾被选为最新，含已过期 PR 状态。 | 选择远程主线的「当前交接摘要」，报告 #26 已集成与交接文字冲突，以及摘要内旧主线 SHA。历史段落中的 #18、#19、#21 与实时状态的冲突被保留为历史证据。#18–#26 均报告 `MERGED`，#1、#6 保持 `OPEN`，两者的检查中均有 `freeze-readiness` 失败。恢复仍要求核验，正式验收字段为 `UNKNOWN_NOT_INFERRED`。 |
| 同为 `0.1.0`，UIM 项目入口 SHA-256 以 `7fa702d3eaff` 开头，#25 源码为 `89f292945852`，显式读取的云端正文为 `55dfcc5eecaa`。 | 现有同步脚本的 `--inspect` 分别报告文件路径、SHA-256、清单差异和匹配的 Git 快照。包来源可用 `MAEF_VERSION.json`、完整清单及可访问的源码 blob 核验。宿主发现和加载仍为 `UNKNOWN`。 |
| UIM `PRODUCT_ROADMAP.md:21` 用 REQ046–050 说明身份与消息；`engineering/traceability/matrix.csv:47–60` 将这五项关联任务协作，身份绑定对应 REQ055。 | 显式传入 MSG/SEC 范围后报告五处错引。80 个候选测试全部报缺可执行断言，100 个缺需求来源的任务供人工识别工程支撑任务。实验或 CI 结果不会升级成产品验收。 |

UIM 双桥场景实际在 100 个隔离的 S1 C11 原型 Core 上运行。源码证据为 `experiments/mvp-s3/mesh.cpp:20–22,210` 和 `experiments/mvp-s4/partition_recovery.cpp:165–187`。既有归档和实时 CI 支持复用这些实验结果，正式百实例验收仍由 UIM 批准的产品接口、用例和 M0/M1 门禁决定。本次复验未重跑 UIM 实验。

## 重放

```bash
maef progress recover --project "$PROJECT_ROOT" --remote
python scripts/verify_skill_sync.py --inspect --project-skill "$PROJECT_SKILL"
python scripts/check_traceability.py \
  --requirements "$UIM_MAIN_SNAPSHOT/registry/requirements.yaml" \
  --tasks "$UIM_MAIN_SNAPSHOT"/engineering/tasks/*/*.yaml \
  --tests "$UIM_MAIN_SNAPSHOT/registry/test_cases.yaml" \
  --roadmap "$UIM_MAIN_SNAPSHOT/PRODUCT_ROADMAP.md" \
  --requirement-prefix MVP-REQ- --roadmap-scope '21=UIM-ENG-MSG-,UIM-ENG-SEC-'
```

追溯检查返回 1 表示有待复核条目，2 表示输入错误。需求使用 `requirements` 列表，测试使用 `test_cases` 列表，任务文件各包含一条已有定义。如果项目有等价数据，可以给脚本传入现有映射或暂存的适配结果。可选 `--goals` 接收目标引用到 REQ ID 列表的映射。可选 `--evidence` 接收 `evidence` 列表，支持 `requirement_id`、`test_id`、`claim`、`kind`、`commit` 和 `receipt` 的结构检查。缺少映射时结果保留未知。路线图扫描支持数值 REQ 编号、范围和短写，语义范围由评审者显式指定。工具只读检查链接及证据形状，证据真实性仍由项目权威复核。

## 回归覆盖

- `tests/test_progress.py` 使用真实 Git 和窄 refspec，覆盖远程独有提交、多提交 squash 后整树等价、开放 PR、离线未知、文件与 Git 元数据保持原样，以及 UIM 同日多节交接和 PR #18–#26 状态。
- `tests/test_skill_sync.py` 覆盖不同读取来源、工作区字节与 Git blob、改动引用后的包来源降级，以及未知宿主状态。
- `tests/test_traceability.py` 覆盖 UIM 的 REQ046–050 路线图错误、缺失链接、候选误报及实验验收混淆。

实时遥测受访问身份与接入条件影响。其他设备本地状态、超出 GitHub 查询上限的历史、未被明确标识的自由文本以及正式验收权威继续由项目复核。
