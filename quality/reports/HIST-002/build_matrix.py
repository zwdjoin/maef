from pathlib import Path
import json,yaml
R=Path(__file__).resolve().parents[3];O=R/'quality/reports/HIST-002';members=json.loads((O/'members.json').read_text());rows=[]
def refs(pid,*paths):
 result=[]
 for path in paths:
  rr=[r for r in members if r['package_id']==pid and r['logical_path']==path];assert len(rr)==1,(pid,path)
  r=rr[0];result.append({'asset_id':r['asset_id'],'package_id':pid,'member':r['member'],'sha256':r['sha256'],'symbols':r.get('symbols',[])})
 return result
def cap(n,name,assets,current,relation,strategy,verification,acceptance,task):
 rows.append(dict(capability_id=f'H2-C{n:02}',name=name,historical_assets=assets,current_implementation=current,incorporation=relation,reuse_strategy=strategy,verification=verification,acceptance=acceptance,next_task=task,approval_status='UNCHANGED_NOT_APPROVED_BY_HIST002'))
p='H2-A01';v='H2-A05';c='H2-A03';z='H2-A06';n='H2-A04'
cap(1,'领域契约/对象追溯/校验器',refs(p,'contracts/tools/validate.py','contracts/tools/compatibility.py','maef/contracts.py','contracts/tests/test_contracts.py'),'docs/contracts仅简版，无完整22+3+3机器契约','已存在未纳入','REUSE','历史同源26参考测试已有记录；本轮静态读，不重跑','保留原格式/摘要与cross-object约束，区分运行/参考模型','B1')
cap(2,'需求修订/变更/基线/Relation示例',refs(p,'docs/domain-contracts-v1_1.md','contracts/examples/demo-project/requirements/revisions/REQ-003/r2.yaml','contracts/examples/demo-project/requirements/changes/CR-001.yaml','contracts/examples/demo-project/requirements/baselines/BL-demo-v1.1.yaml'),'knowledge requirement类别+任务字符串；无等价修订域','已存在未纳入','ADAPT','示例与Schema存在；不是实际业务批准','保留原ID/修订/摘要；示例标fixture，不伪造批准','B1')
cap(3,'Ed25519审批与操作员工具',refs(p,'maef/governance.py','scripts/operator_sign.py','tests/test_p2.py'),'knowledge.approve为文本/摘要；不同信任级别','部分能力重叠，历史原件未纳入','ADAPT','同源15项P2记录；真实身份/密钥托管未验收','保留签名链、离线信任根及已知H-01边界，不代签','B3')
cap(4,'SQLite执行/attempt/CAS/租约/fencing',refs(p,'maef/store.py','tests/test_core.py'),'src/maef/storage.py/tasks.py为简化模型','部分能力重叠，历史原件未纳入','ADAPT','同源Core18记录；C-01/C-02/H-01既有记录','并行保留两代源；先契约映射再运行库迁移，不覆盖','B3')
cap(5,'事务Event/Outbox与unknown对账',refs(p,'maef/store.py','contracts/runtime/reference_store.py','contracts/tests/test_runtime.py'),'当前只有PENDING通知，无历史runner.start投递','部分能力重叠，历史原件未纳入','ADAPT','参考pending保留≠外部重放；历史unknown恢复记录已定位','区分通知/intent，未知副作用不自动重放','B3')
cap(6,'Coordinator计划与有界批调度',refs(p,'maef/coordinator.py','tests/test_core.py'),'仅角色文档，无运行时Coordinator','已存在未纳入','ADAPT','Fake/Mock已有记录，真实闭环/容量未证明','保留现有实现与全部测试；真实调度另行授权','B3')
cap(7,'CodexCLI/FakeRunner结果契约',refs(p,'maef/runners.py','tests/test_core.py'),'doctor仅检测可执行文件','部分能力重叠，历史原件未纳入','ADAPT','Mock和旧probe有证据；实际模型未验收','原生协作与有界Runner职责分开，不能用Mock冒充实跑','B3')
cap(8,'多种Worktree管理/范围检查',refs(p,'maef/runners.py')+refs(v,'scripts/engine.py')+refs(z,'scripts/engine.py'),'当前仅约束文档','已存在未纳入','ADAPT','三种实现和相关测试源存在；语义不同','保留attempt与task生命周期差异，整合路径接口不合并DB','B3/B4')
cap(9,'QualityGate/集成提交/独立接受收据',refs(p,'maef/quality.py','tests/test_p2.py'),'finish非空文件不是等价Gate','部分能力重叠，历史原件未纳入','ADAPT','同源P2测试有记录；完整树/外部CI未验收','保留候选/测试/commit/签名绑定；保留已知缺口','B3')
cap(10,'SessionBridge会话/心跳/消息/游标',refs(p,'maef/session_bridge.py','tests/test_bridge.py'),'session archive仅知识捕获','部分用途重叠，历史原件未纳入','ADAPT','同源16项记录；无跨机认证传输','保留原表/trigger与消息非可信边界，不重写桥','B3')
cap(11,'最小MCP stdio协作接口',refs(p,'maef/mcp_server.py','tests/test_bridge.py'),'当前无MCP服务','已存在未纳入','ADAPT','stdio模拟有历史测试；实际Codex注册未验收','先保留MCP原接口，再隔离验证，不自动配置宿主','B3')
cap(12,'状态导出/上下文/交接',refs(p,'maef/session_bridge.py')+refs(n,'skill/maef/references/persistence.md','skill/maef/assets/templates/WORKLOG.md'),'context.build+四入口，部分互补','部分能力重叠，原件未纳入','MERGE','有界/导出基础已有证据；快照不授权','保持正文与运行摘要分层，按来源关联不自动批准','B2/B3')
cap(13,'Editable安装兼容补丁',refs(p,'setup.py','INSTALL_TROUBLESHOOTING.md','pyproject.toml'),'当前安装0.1.0，不含历史兼容shim','已存在未纳入','REUSE','仅新增2件静态确认；Linux兼容未实跑','先按历史原件保留，仅验证包安装，不改核心版本','B1')
cap(14,'多项目部署/managed哈希锁/安全升级',refs(v,'scripts/multi_agent.py','tests/test_framework.py','templates/project.json','framework.json'),'projects.integrate仅候选JSON，无managed升级','部分用途重叠，历史原件未纳入','ADAPT','3.2源码含init/validate/upgrade；相关测试源存在未跑','验证保留自定义文件/冲突拒绝；原升级非跨系统事务','B4')
cap(15,'GitHub当前SHA/非作者/权限人审验证',refs(v,'scripts/github_gate.py','templates/multi-agent-quality.yml'),'当前没有等价GitHub人审验证器','已存在未纳入','ADAPT','API代码存在；包内无专用测试/真实服务证据','复用平台身份验证，外部夹具/服务验证另列，不重写','B4')
cap(16,'受保护基线Task-ID范围门禁',refs(c,'scripts/policy_gate.py','policy_tests/test_policy_gate.py','.github/workflows/quality-gate.yml','tasks/approved/TASK-001.json'),'AGENTS规则+基本CI，非保护基线范围执行器','部分规则重叠，历史原件未纳入','ADAPT','4项Mock测试源+draft示例；本轮未运行','保留base commit读取/治理路径保护，示例不当批准','B2/B4')
cap(17,'指标采集/标签同步/成熟窗口聚合',refs(v,'scripts/metrics_ingest.py','scripts/github_sync.py','scripts/engine.py')+refs(n,'skill/maef/scripts/metrics-summary.sh'),'无等价运行指标模块','已存在未纳入','ADAPT','代码存在；README多处说待扩展与代码矛盾；未跑','按实现恢复手工/CI观察和按需同步；不同分母/窗口不可混算','B4')
cap(18,'原生Skill模式/角色/持久化工作流',refs(n,'skill/maef/SKILL.md','skill/maef/references/complexity.md','skill/maef/references/delegation.md','skill/maef/assets/project-template/.codex/config.toml'),'根AGENTS有相似规则，未安装Skill原包','部分规则纳入，Skill原件未纳入','ADAPT','29件与此前Downloads字节相同；仅语法/规则记录','按原件留档、冲突合并评审；不自动激活/代替宿主权限','B2')
cap(19,'角色扩展/三种workflow配置',refs(v,'agents/platform_driver.toml','agents/build.toml','agents/integration.toml','workflows/embedded.json','workflows/standard.json','workflows/bugfix.json'),'只有三种治理角色，无等价模板全集','部分概念重叠，原件未纳入','ADAPT','角色/流程数据存在；不代表原生角色已运行','保留embedded专家资产，按需部署，不强制所有项目启用','B2')
cap(20,'JSON阶段引擎/修订/文件锁/审计',refs(v,'scripts/engine.py','tests/test_engine.py'),'SQLite简化任务，状态不同','部分能力重叠，历史原件未纳入','ADAPT','有2项引擎测试源码；本轮未执行','保留NEW→ACCEPTED域；本地flock不是跨机一致性','B4')
cap(21,'高影响假设/最小变更/API证据控制',refs(z,'scripts/engine.py','templates/requirements.md','templates/minimal-change.md','templates/api-evidence.md','tests/test_engine.py'),'当前只有规则或非空证据检查','部分规则重叠，历史原件未纳入','ADAPT','gate_check文本检测存在；不等于API真实性验证','先基线复测，保留控制意图；文本存在与真实测试/批准分开','B4')
cap(22,'两次失败RCA/变更回归记录',refs(z,'scripts/engine.py','templates/rca.md','tests/test_engine.py'),'当前无等价attempt/RCA记录器','已存在未纳入','ADAPT','attempt/add_change/gate_check及测试源存在；未执行','恢复失败记录与RCA控制，不新造同类记录器','B4')
cap(23,'风险/影响映射配置与执行边界',refs(z,'gates/policy.toml','scripts/engine.py','templates/approval.md'),'当前无自动影响映射','部分历史实现，配置存在','ADAPT','risk.paths/impact_map存在；engine实际主要看显式risk_categories，未见完整自动映射','先验证实际使用的配置键；未接线部分列修复/适配，不称全实现','B4')
cap(24,'构建/测试命令和真实输出采集',refs(v,'scripts/ci_project.py','scripts/engine.py')+refs(z,'scripts/engine.py'),'基本Python CI，无多项目命令运行器','部分能力重叠，历史原件未纳入','ADAPT','v3.2 argv、v3.3 shell/单evidence文件不同；未跑','保留原命令/退出码，明确多步证据覆盖与策略不相等','B4')
cap(25,'CI/CODEOWNERS/PR模板/策略分层',refs(c,'.github/CODEOWNERS','.github/pull_request_template.md','docs/POLICY.md')+refs(v,'templates/multi-agent-quality.yml')+refs(z,'.github/workflows/framework-ci.yml'),'基本测试/文档CI，未有等价模板集','部分规则重叠，原件未纳入','ADAPT','配置源存在；占位owner/required checks未部署验证','保留多套执行信任源差别，不能直接覆盖当前CI','B2/B4')
cap(26,'架构/运维/验证报告/模板体系',refs(p,'docs/ARCHITECTURE_P1.md','docs/ARCHITECTURE_P2.md','docs/ARCHITECTURE_P2_5.md','VALIDATION_REPORT.md','VALIDATION_REPORT_P2_5.md')+refs(v,'docs/V31_CHANGELOG.md','docs/V32_GUIDE.md')+refs(z,'README.md'),'已写评审摘要，不等于原全文入库','部分引用，历史全文未纳入','REUSE','历史报告是来源声明；本轮不把75/59自动记为新测试','原文完整留档+独立勘误，不改原作者报告/批准状态','B1/B2')
cap(27,'历史数据格式/fixture/日志与迁移元信息',refs(p,'contracts/runtime/schema.sql','examples/v1_1_demo_reference/.multiagent/project.yaml')+refs(v,'templates/state.json','templates/task.md')+refs(z,'templates/task.json'),'当前.maef/runtime state和知识表为新格式','部分用途重叠，原件未纳入','ADAPT','示例/格式存在，未发现真实业务历史库/签名发布','保持.multi-agent/.multiagent/.codex-multi-agent/.maef命名空间，不原地互开库','B1/B3/B4')
cap(28,'知识正文capture/propose/approve/publish','本六包未定位等价正文生命周期；Bridge/需求修订不能替代','src/maef/knowledge.py已存在该基础能力','当前支持；历史等价未发现（限六包）','KEEP','C-03/C-04既有证据；不是凭当前缺失推历史缺失','先恢复所有历史源再决定P0补缺；保留原P0草案待重新映射','B5')
cap(29,'UIM专属薄适配及验收','本六包未定位UIM专属已验收实现；通用loader不等价','projects.py仅候选集成','当前候选支持；历史专属未发现（限六包）','UNKNOWN','没有访问/修改UIM；不能证明所有历史都无实现','保留边界，获得对应项目材料/授权后单独验证','B5')
cap(30,'生产发布来源/远程持久守护/自动业务批准','本六包未定位完整生产实现；P2报告明确部分不提供','当前也不提供完整能力','限定缺失/未证明，不是全历史不存在','UNKNOWN','开发manifest/原生角色描述不是生产证据','不得以文件存在或新版本名宣称生产完成；另立来源/兼容验收','B5')
# Normalize non-file evidence to explicit absence, not a forged source pointer.
for row in rows:
 if isinstance(row['historical_assets'],str):row['historical_search_result']=row.pop('historical_assets');row['historical_assets']=[]
path=R/'docs/research/HIST-002-能力对照矩阵.yaml';path.write_text(yaml.safe_dump(dict(review_id='HIST-002',status='PROPOSED_RECORD_ONLY',comparison_commit='3a7662abf17d6060a03a0462a18547914040c31c',scope='六个attach包的完整成员；不代表全球历史材料全集',capabilities=rows),allow_unicode=True,sort_keys=False,width=110))
# Every member gets at least one traceable capability family, without claiming execution.
for r in members:
 pth=r['logical_path'];pid=r['package_id'];ids=[x['capability_id'] for x in rows if any(a['asset_id']==r['asset_id'] for a in x['historical_assets'])]
 if not ids:
  if pid in ('H2-A01','H2-A02'):ids=['H2-C01' if 'schemas/' in pth or pth.startswith('contracts/tools') else 'H2-C27' if 'examples/' in pth else 'H2-C26']
  elif pid=='H2-A04':ids=['H2-C18']
  elif pid=='H2-A03':ids=['H2-C25']
  elif pid=='H2-A05':ids=['H2-C19' if pth.startswith(('agents/','workflows/')) else 'H2-C26']
  else:ids=['H2-C21' if pth.startswith(('templates/','agents/')) else 'H2-C26']
 r['capability_ids']=ids
(O/'members.json').write_text(json.dumps(members,ensure_ascii=False,indent=2)+'\n')
print('30 capabilities; every one of 389 members assigned a trace family')
