# 下一能力建议：H2-C01 只读领域契约校验

日期：2026-11-29（Asia/Shanghai）。状态 **PROPOSED / NOT IMPLEMENTED / NOT APPROVED**。本轮只核查历史实现、独立验证并提出边界，不授权实施、Schema变更、签名批准、数据库迁移或UIM升级。

## 选择依据与依赖

依据 batch1-capabilities.yaml 的30类全量映射、batch2-capabilities.yaml 的运行增量及 management/tasks/HIST-002-恢复优先开发计划.md，H2-C16范围检查已随PR #2合并。下一项推荐 **H2-C01 中的离线只读结构/摘要/本地引用校验**，候选入口 `maef contract validate --path PROJECT --schema-version 1.1`。不顺延“第二批之后第三批”的预设，不优先新增scope-audit证据校验器。

| 候选 | 依赖/收益判断 |
|---|---|
| H2-C01（推荐） | 完整22个v1.1参考Schema、原校验器、示例和26项测试均已恢复；本轮独立环境26项通过，PyYAML/jsonschema/referencing依赖可用。无需批准数据库映射、运行任务或外部信任根即可校验本地文档，且为H2-C02/03等后续接入打基础。 |
| H2-C03/04/06/09/10 | 签名、状态、Coordinator、QualityGate、Bridge涉及信任根、持久状态或契约映射；不是当前最小接入。 |
| H2-C14 | managed升级有实现，但写入策略、冲突保护及安装命名空间仍需明确，不能把恢复包直接当消费项目升级批准。 |
| H2-C15/25 | 平台人审/自动Gate/仓库规则不在本次授权；不能以现有CI成功推断这些能力已部署。 |
| H2-C17 | 指标原件存在，但输入粒度/分母/成熟窗口的口径待确认；当前收益不如先接入明确的契约校验。 |
| H2-C28 / 旧scope-audit离线复核建议 | 前者属于未发现等价历史正文对账器的残余缺口，后者会新增功能；先复用已有完整校验成果。 |

“依赖已满足”是指来源、参考实现、隔离依赖和原有基线测试已具备；不意味着已完成当前运行接入或生产验收。可在获准范围后开始最小适配，不需要等待全部十项ADR批准。若要变更Schema、摘要语义、审批信任或状态模型，必须另提具体决策，不能夹带实施。

## 历史来源与精确复用边界

来源均在 historical/manifest.json，包级摘要、成员摘要及重复关系不改变：

- H2-A01:004：historical/originals/core-p2.5/maef_core_p2_5/contracts/tools/validate.py；SHA256 `24f18f3b384e5b3f15620eb6b3dfcb846d775ada821de2359031b0ece9f5116a`。复用 PATTERNS、Schema registry、canonical_digest、validate_project 跨对象规则。
- 同树 contracts/schemas/v1.1/*.schema.json：22个参考Schema，逐件按manifest校验；参考Schema版本1.1不等于发行版本0.1.0。
- H2-A01:035：contracts/tests/test_contracts.py；SHA256 `f940aa74d0695262195f75a040a67023db47e4da4bccd31c999b47e230d1bf8a`，包含参数化的26项；其兼容协商用例不是拟接入CLI的运行能力。
- 同树 contracts/examples/demo-project/：原有结构、摘要、历史修订、锁定基线及负向测试夹具来源；所有示例批准均为fixture。
- H2-A01:087 maef/contracts.py 是另一运行层loader，**不与参考层强行合并**；H2-A01:005 compatibility.py 的Runner能力协商本次也不接入。保留这些来源供后续对应能力使用。

复用策略 ADAPT：原件不动，在维护模块适配路径定位、错误处理、只读安全及CLI输出，沿用原语义；不是重新定义领域模型。不把historical加入默认PYTHONPATH，不安装另一个同名maef包。

## 拟申请允许修改的路径（非本轮实施许可）

- `src/maef/contract_validation.py`：受维护适配；`src/maef/cli.py`：显式子命令，延迟加载依赖。
- `src/maef/contract_schemas/v1_1/*.schema.json`：只复制上述22个Schema的相同字节，附来源清单；不得改字段、版本或摘要。确保wheel含资源，不靠仓库相对路径。
- `pyproject.toml`：仅可选 contracts 依赖和Schema package-data，不改发行版本或增加默认依赖；未安装可选依赖时输出明确错误，不运行pip自动安装。
- `tests/test_contract_validation.py`、`tests/fixtures/contract_validation/**`：真实临时项目/负向输入，夹具来源标明fixture。
- `.github/workflows/ci.yml`：仅安装测试所需可选依赖和执行测试/包资源验证；不部署GitHub Gate、不改仓库保护、CODEOWNERS或人审授权。
- `docs/contracts/CONTRACT_VALIDATION.md`、`docs/restoration/`对应能力增量/来源记录、`quality/reports/contract-validation/`、根README/CONTEXT/PROJECT_STATUS/HANDOVER及本管理计划入口。

`historical/originals/**`、`historical/manifest.json`、`historical/provenance/**`、现有数据库/任务状态模块、UIM、版本标签均在拟修改范围之外。维护层Schema副本的摘要必须和原件一致，原件不能“顺手修复”。

## 必须处理的问题与证据

本轮探针脚本和实际JSON：quality/reports/pr2-merge-2026-11-29/probe_contract_validator.py、contract-probes.json。全部在临时副本，未改原件；示例输入真实得到22文档且无错误。

| 问题 | 实际输出/影响 | 接入前处理 |
|---|---|---|
| 非法嵌套结构仍进入语义阶段 | 把requirements/modules.yaml的modules改成字符串，得到未捕获 `AttributeError: 'str' object has no attribute 'get'`。非法输入导致崩溃、没有完整诊断；中风险。 | 先记录结构错误，再跳过不安全的语义访问；固定错误模型，不以捕获异常后返回PASS处理。保留合法输入的原规则。 |
| YAML重复键 | 对project.yaml重复project_id，原实现PASS（safe_load最后值覆盖）。有歧义的身份/批准/摘要输入可能被静默解释；中风险。 | 严格拒绝重复mapping键，记录文件/字段位置；覆盖不同值及嵌套重复键。 |
| 根目录外软链接读取 | 把project.yaml替换为指向项目根外相同内容的symlink，原实现PASS。若项目来自不可信来源，读取范围不受根目录约束；高风险的边界缺口。 | 校验叶子及父目录链接/解析路径，拒绝根外读取；不得在错误输出回显外部文件内容。应覆盖父目录symlink、循环链接。 |
| 当前包的资源和依赖接线 | 原工具根据自身ROOT找Schema；当前src没有该资源或可选依赖配置。属于接入缺口，不是历史功能未实现。 | 打包同字节Schema、离线registry且禁止远程$ref获取；测试editable与wheel资源，缺依赖/缺Schema均失败关闭。 |
| 摘要与信任边界 | 原实现使用Python sort_keys/UTF-8紧凑JSON、allow_nan=False。不是跨语言JCS，也不验证外部审批身份。 | 冻结算法/测试向量；不换算法、不称签名审批已接入；错误/报告清楚区分结构、摘要、本地引用与真实信任。 |

前三项已由独立探针复现，后两项为代码与运行接入审查结论，未实施修复；恶意YAML资源耗尽、所有网络$ref行为及跨平台路径并未本轮验证，需要验收负向用例。

## 最小任务与验收

| ID | 目标/依赖 | 交付与验收 |
|---|---|---|
| CV-01 | 明确接口和保持原语义；本建议范围获准即可 | 固定显式path/schema-version、JSON字段/来源/退出码及只读边界；22参考Schema摘要和原件一致；文档不把PASS当批准。 |
| CV-02 | CV-01；复用原校验器 | 适配维护模块和资源；保留原摘要/本地引用/版本绑定/依赖DAG等语义；拒绝上述三项问题，缺依赖/资源/不支持版本返回ERROR。无数据库/Coordinator接线。 |
| CV-03 | CV-02 | 独立26项参考测试保持通过（不宣称26项全部变成CLI能力）；新CLI验收覆盖合法示例、摘要篡改/缺失引用/重复身份/循环依赖、畸形嵌套/重复键/软链接/外部$ref/未知版本、缺依赖/Schema；JSON PASS=0/FAIL=1/ERROR=2。 |
| CV-04 | CV-03 | 含空格路径、脏树/未跟踪文件下，前后项目及.git内容/模式/mtime不变；无MAEF初始化/DB/hooks/外部命令/网络。wheel和editable均能离线读取22个资源；当前46项保持通过，默认发现不混历史包，原件/来源检查通过，独立PR待评审。 |

预期验证命令（**尚未实施或执行，不能当实际结果**）：

```bash
python -m unittest discover -s tests -p test_contract_validation.py -v
python -m unittest discover -s tests -v
python scripts/history/verify.py
maef contract validate --path '/tmp/fixture project' --schema-version 1.1
```

安装可选依赖及wheel烟测需用临时venv；原有参考26项在其临时副本执行 `python -m pytest -q -p no:cacheprovider`。具体全套数量以新增用例实际执行为准，不能预填通过数。只在此部分能力验收后将H2-C01对应**只读参考校验子能力**标记已接入，H2-C02/03/运行层loader/可信兼容协商仍不变。


2026-11-29实施状态覆盖：用户已明确授权CV-01～CV-04的只读参考校验子能力，限定源文件/Schema字节/预算/只读/打包边界；本建议原文保留为审批依据。不代表其他ADR、Schema语义、数据库或生产批准。实现契约见../contracts/CONTRACT_VALIDATION.md，当前运行增量见H2-C01-capabilities.yaml；本轮独立PR待审。
