# H2-C01：只读参考契约校验

范围：CV-01～CV-04获得限定实施授权，独立PR待审；不批准其他ADR、Schema语义、数据库迁移、生产使用或UIM升级。只支持历史**参考层 v1.1**，不替换当前任务状态模块、运行层loader、签名审批或兼容协商。

```bash
python -m pip install -e '.[contracts]'
maef contract validate --path '/absolute/project with spaces' --schema-version 1.1
```

显式path和schema-version必填（缺失时JSON ERROR）；CLI未知选项等语法错误遵循argparse的stderr/退出码2。第三方库只在此命令内部延迟加载，缺依赖输出DEPENDENCY_MISSING及安装说明，不运行pip。普通基础CLI继续无第三方运行依赖。

## 复用、资源与适用数据

维护模块src/maef/contract_validation.py适配历史H2-A01:004 contracts/tools/validate.py；来源/22个Schema/22个输入文档及夹具辅助文件逐件映射见docs/restoration/H2-C01-source-map.json。Schema原字节、$id/$ref不变；安装包通过importlib.resources读取，并核对22个名称及SHA256。所有引用仅能在内置Registry中解析，未知引用失败关闭；无HTTP、file URI或任意文件获取器。不把输入里的$ref当作新Schema。

沿用原PATTERNS、结构规则、canonical_digest、历史需求修订/基线锁定、审批字段本地关系、跨项目引用、任务DAG、contract/result绑定及fencing字段一致性规则。DAG使用显式栈避免深链递归；不改变边和循环判定。摘要仍是Python json.dumps(sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)后的UTF-8 SHA256，带sha256:前缀；不是跨语言JCS。

扫描模式在每次结果patterns中完整列出：.multiagent静态配置和example运行记录、requirements修订/变更/决策/基线、releases、work-items任务/bug、relations、evidence/EVI-*.yaml。不是任意YAML全仓扫描；模式以外文件（含Git工作树未提交的无关文件）不参与。读取当前工作树字节，不解析Git引用或验证提交来源。所有历史demo批准是fixture，本地字段匹配不等于外部身份认证或签名验签。

## 输入策略与预算

- SafeLoader语义，所有mapping键必须是字符串；拒绝根级/嵌套重复键，**相同值也拒绝**。拒绝YAML合并键（包括字面量`<<`），不做静默merge/覆盖。不执行自定义对象标签。单文件只允许一个YAML文档且根为mapping。
- **别名预算0**：任何AliasEvent均ERROR，包括递归/指数扩展别名；锚点可声明但不能被引用。先流式检查解析事件预算，再构造对象。
- 默认单文件1,048,576字节；所有匹配文档合计16,777,216字节；匹配文档最多1,000份；通配目录扫描项合计10,000；单文件集合嵌套64层、解析事件20,000；诊断最多200条，另可附1条终止诊断。解析事件含键/值/集合等，不是业务记录数。
- CLI固定上述预算并报告budgets/usage。Limits仅是受维护Python接口的测试/嵌入参数，调整预算不构成生产安全认证。预算超限、IO错误或扫描不完整均ERROR，不能把部分扫描当PASS。

## 只读与结构失败

输入项目根先显式规范化为真实路径；根路径别名可指向所选择的根，根内匹配路径的叶子和父目录**所有软链接均拒绝**（包括内部链接和循环链接）。基于目录fd逐层O_NOFOLLOW打开，只读普通文件，不读FIFO/设备。读取上限后检查文件inode/size/mtime，变化返回SOURCE_CHANGED。拒绝链接/IO诊断只含项目相对路径或错误码，不回显根外内容。

不初始化Git或MAEF，不调用Git、项目命令、hooks、模型、数据库或任何子进程；不写项目报告、文件、索引、引用、配置。JSON仅到stdout。只读验证比较整个临时项目及.git的文件内容、文件/目录模式和mtime，允许atime因操作系统读取变化，不声称OS级沙盒或敌对并发文件系统认证。

任何文档解析/结构/重复身份错误都记录诊断，继续在预算内扫描其他匹配文档；之后保守地跳过**全部摘要及本地引用语义检查**，输出checks.semantic=SKIPPED和skipped_checks说明，返回FAIL。不会对不合法的嵌套类型执行unsafe语义访问。扫描/资源/库故障导致的ERROR也标明剩余检查未完成，不转为PASS。

## JSON与分类

- **PASS / 0**：扫描完整，全部结构、摘要和本地引用检查执行并无错误。仅在上述有限范围内有效。
- **FAIL / 1**：读取完整但输入不符合参考契约，例如YAML语法/重复键/合并键/键类型错误、Schema违反、身份重复、缺失描述文件、摘要或引用/DAG不一致。结构失败会跳过语义；FAIL不代表全部语义已执行。
- **ERROR / 2**：无法可靠完成校验，例如缺参数/依赖、未知版本、Schema缺失/改动/未知引用、路径/链接/文件类型/IO错误、预算超限、读取变化、意外库或语义异常。扫描完成与语义完整性分开报告。

结果字段：report_version=1、status/exit_code、schema_version、规范化project、source_asset、notice、patterns、budgets/usage、sources（每件path/kind/size/SHA256）、schema_sha256、diagnostics（code/path/location/message）、scan_complete、checks（structural/semantic）及skipped_checks。资源/输入未建立前相应字段缺省；location为YAML行列或Schema字段路径。诊断不回显原始YAML片段；消费者依赖code而非异常文本。相同字节、版本和预算下结果相同，不写持久审计状态；调用者可将stdout保存为自己的证据。

常见FAIL码：YAML_INVALID/YAML_MAPPING_REQUIRED/YAML_DUPLICATE_KEY/YAML_MERGE_FORBIDDEN/YAML_INVALID_KEY、SCHEMA_VIOLATION、DUPLICATE_IDENTITY、SEMANTIC_VIOLATION。ERROR码：INPUT_REQUIRED、UNSUPPORTED_SCHEMA_VERSION、DEPENDENCY_MISSING、SCHEMA_RESOURCE_INVALID、UNSAFE_LINK、INVALID_DIRECTORY、UNSUPPORTED_FILE、IO_ERROR、SOURCE_CHANGED、*_BUDGET_EXCEEDED、VALIDATION_INCOMPLETE。

## 验收与历史差异

CI分别运行无可选依赖的原46项及缺依赖CLI验证、完整安装的所有维护层测试、原件临时副本26项参考测试、离开源码目录的全新wheel安装/22资源/CLI烟测。维护层未安装可选依赖时测试直接失败，不使用skip伪装通过。

实际证据在quality/reports/contract-validation/。初次额外parity比较发现：原测试对结构非法的lease_epoch=0还期待fencing消息，而维护层按授权跳过语义，因此该比较25通过1失败，原26项未变且单独全通过。保留比较失败原输出，**不宣称维护层26项直接等价通过**；新增维护层以结构合法但不匹配的epoch验证fencing，另测结构失败后的跳过行为。

剩余限制：不验证人类批准或签名、Git真伪、真实Runner、SQLite事务或业务验收；不打开UIM。资源预算不是CPU/内存硬隔离，不支持非POSIX descriptor/no-follow平台；敌对并发目录移动/替换没有完整原子快照保证。历史来源未提供明示许可证，原NOTICE边界保留；本轮不发布/重新许可。

格式依赖边界：jsonschema默认安装可能不启用date-time检查，因此contracts额外包含rfc3339-validator；运行时确认date-time已注册，否则DEPENDENCY_MISSING失败关闭。尊重原Schema既有format声明，不改Schema。非法日期负向测试防止静默放宽。

首次Python3.13 CI故障是测试的os.scandir全局注入同时拦截了包资源迭代；注入改为仅项目目录fd，保留IO_ERROR/扫描不完整/无内容泄漏断言。原失败步骤与jobs元数据保存在本批证据，未删除用例或降低标准。
