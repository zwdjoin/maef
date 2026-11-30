# 只读候选证据完整性

实现入口maef.candidate_evidence.evaluate(policy,evidence,root,commit)、confined、result。仅Python标准库，不加载contracts可选依赖。输入为已解析对象与项目根目录/40位commit，返回原UIM候选格式decision/blocked/formal_acceptance/limitation；BLOCKED或READY_FOR_INDEPENDENT_REVIEW，永不ACCEPTED。调用方负责实际Git HEAD与项目策略、严格JSON/YAML解析、命令退出码。

来源：UIM PR6 ca23a05ad64f5ed77f922bb5590cb77311715f76 tools/m0/gates.py。仅提取结构、摘要、提交绑定、路径安全及评审人元数据比较，不复制产品Schema或门禁清单；元数据不认证身份。UIM兼容包装保留原CLI、输入加载、exit2及任务覆盖检查。迁移前后相同policy/evidence输出相同。没有审批权限转移、第二任务库或新调度器。

required_gates非空、组内名称唯一，release_gates可空；各证据PASS且commit匹配、reviewer非空且不同implementer、有非空且路径唯一的文件摘要集。拒绝不安全相对路径、叶子/父目录符号链接、特殊/缺失文件及不匹配摘要。缺失、畸形、旧SHA均BLOCKED。加载预算、跨文件快照和非合作并发修改不在本接口保证内；调用方只对受控本地证据运行，不能拿元数据校验承担可信验收。只读且无状态，中断后重复调用重新核对，不恢复或批准正式任务。

MAEF原scope-audit核对提交范围，progress记录需求任务测试提交证据关系，reference-review管理部署外部引用；它们均不能代替本候选完整性检查或正式批准。UIM的sources/baseline/业务契约及M0门禁继续由项目提供，不内置于框架。

## 本轮确定性边界补充

每组门禁最多256项，每项最多256个artifact，单文件最多16MiB；超限BLOCKED，不读取完整大文件后才判断。根目录必须为普通目录，拒绝根级链接；父目录/叶子链接继续拒绝。无状态只读检查中断后从原输入重算，不续写任务。approved/actor及reviewer自述不能认证身份；即使完整性READY，formal_acceptance仍false。预算属于本候选检查器的资源边界，不降低任何项目必需门禁或测试阈值。非合作并发/跨文件快照仍未保证。
