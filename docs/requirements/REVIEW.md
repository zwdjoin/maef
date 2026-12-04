# 需求管理轻量实现独立评审

日期：2026-12-04
评审对象：`src/maef/requirements.py`、`src/maef/cli.py`、`src/maef/progress.py`及对应测试/规则。

## 结论

建议接受本批范围，附带已识别限制：该命令是Markdown记录格式与证据字段存在性检查，不是证据真实性或内容关联校验，更不是正式产品验收。命令输出明确将`product_acceptance`置为`NOT_ASSESSED`。

## 检查边界

- 格式校验：检查可识别标题、编号重复、状态字段及声明的状态名。
- 证据关联检查：当前仅检查升级状态要求的批准/实现/验收引用字段是否非空；**不解析路径/提交/哈希、不确认引用目标存在或与该需求相关**。
- 正式验收：不执行测试、不判定验收条件、不认证身份或批准。VERIFIED字段齐备至多表示记录结构完整；结果总包含`product_acceptance=NOT_ASSESSED`，退出0仅为结构VALID。
- 项目状态兼容：支持显式声明“状态映射”的本地状态词；不推断其语义，不改项目权威状态。
- 隔离与只读：路径参数指向调用者所选的单文件；工具只读该文件，不初始化项目、不创建数据库或写文件。两个仓库可各用自己的路径/编号/状态。本批未把MAEF REQ-001写入Skill资源正文或默认部署模板。

## 验证

- 独立评审发现并修正：旧措辞容易让人将“字段存在”理解为证据已关联。实现docstring、输出notice、每条记录的`product_acceptance`及本评审现明确上述边界。
- 需求工具回归：重复ID、缺失批准/实现/验收字段、自定义状态映射、两个独立注册表、CLI实际输出均有测试。
- Worktree探测用例：本分支与干净基线`5932470082fd395af48663df60e404d5f34b0bf4`分别运行均失败，结果均为`StopIteration`，未发现预期链接worktree。准确命令输出分别保存在同目录`worktree-current.txt`和`worktree-baseline.txt`。本轮`progress.py`只改check返回字段，不涉及`_worktrees`；这是基线问题而非本轮回归。未更改无关worktree实现或删除测试。
- Wheel：`maef_core-0.1.0-py3-none-any.whl`源码外安装，包内Skill同步清单核验PASS；安装后`maef --version`为0.1.0，CLI help及`requirement check`可执行。wheel SHA与构建记录见`wheel-verification.json`。
- 全量测试实测228 passed、38 subtests、1 failed（上述基线失败）；不能标为全量通过。排除该单一已证实基线失败后MAEF/进度测试64 passed、10 subtests。

## 风险与后续

校验器没有通用的证据路径/提交语义，因为项目需求格式各异；不应据此自动升级状态。若未来具体项目需要机器检查引用，应在该项目格式和明确授权下扩展适配，不建立第二套需求数据库或状态引擎。当前没有阻断本批新增需求记录及轻量规则使用的实现缺陷；全量测试仍有已知基线失败，持续保留并单独跟踪。
