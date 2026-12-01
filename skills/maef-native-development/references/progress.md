# 需求变更、任务、测试、提交与恢复

仅在跨会话恢复、多Agent协调、正式验收或项目明确要求时记录详细关联；普通小改动沿用当前任务/提交即可，不强制建立全套过程记录。不要迁移或替换现有正式任务状态权威。

## 主Agent负责的更新点

接到需求变化时记录变更编号、来源定位、是否仍是提案、影响任务与验收；拆任务时记录依赖、允许路径、负责Agent及本次run标识。子Agent返回变更、实际命令/退出码、原始失败/成功证据、准确实现SHA及剩余问题，主Agent核对后单点写账本。

测试每次运行用新TEST ID，保存所属任务、命令、exit/result、实现SHA及项目内证据SHA256。失败记录不可覆盖为成功，复跑新建ID；NOT_RUN不能当PASS。任务DONE前必须有当前实现提交及同SHA的所需PASS记录，变更范围和前置依赖仍要满足项目规则。字段AUTHORIZED/DONE是协调记录，不认证授权或正式验收。

## 显式命令

- `maef progress init --project ROOT --project-id ID`：只在项目选用账本后显式初始化，不覆盖现有记录，不建SQLite。
- `maef progress record --project ROOT --input SNAPSHOT.json --expected-revision N --note '本次核对与变化'`：保存完整关联快照并保留历史。先读取最新revision；遇冲突重读协调，不盲目覆盖。输入结构按框架PROJECT_PROGRESS契约填写，不用假SHA或伪造审批来通过检查。
- `maef progress check --project ROOT`：只读核对引用、依赖、提交与证据。
- `maef progress recover --project ROOT`：只读恢复任务阶段、checkpoint、阻塞和下一步，并核对代码范围是否已改变；不会执行记录命令、自动领取或重放操作。

只在记录能改善恢复、验收或协作时更新关键进展；不要为每次普通测试或小提交重复写日志。需要证据绑定时按项目要求记录。不要要求证据提交包含自身SHA。

## 新会话恢复

先检查实际 Git 状态，读取适用规则及最近有效状态/交接；账本启用时运行只读 recover。仅对当前任务相关的证据/代码变化做复核。发现影响结果或恢复的实质不一致时先解决；元数据提交不应误认为产品代码改变。

跨会话继续同一开发批次时，先恢复原功能分支及现有 worktree；不能因会话中断或任务编号变化新开分支。确认分支确实缺失或范围独立后，才按 `AGENTS.md` 的条件新建并提示用户。

TASK/STATUS/WORKLOG/HANDOVER只放必要摘要与.maef/progress.json revision引用，避免多个Agent分别维护相互矛盾的状态。项目已有数据库正式任务状态仍由既有接口管理，账本不伪装scheduler/lease/验收收据。已有project-sidecar引用正常变化应按原复核流程处理，不手改部署锁。
