"""Review-artifact checks, not implementation acceptance of the proposed scanner."""
from pathlib import Path
import ast,hashlib,json,re,subprocess
import yaml
R=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
index=(R/'docs/research/REVIEW_INDEX.md').read_text()
base='13306414b8d9a942dd577ba19166375b8ff749af'
refs=yaml.safe_load((OUT/'capability-evidence.yaml').read_text())['capabilities']
assert len(refs)==17 and len({x['capability_id'] for x in refs})==17
reference_count=0
for c in refs:
 for key in ['current_source','historical_source','current_tests','historical_tests']:
  for ref in c[key]:
   p=Path(ref['path']);assert p.is_file()
   assert hashlib.sha256(p.read_bytes()).hexdigest()==ref['sha256']
   assert any(isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==ref['symbol'] and n.lineno==ref['line'] for n in ast.walk(ast.parse(p.read_text())))
   reference_count+=1
assert len(yaml.safe_load((R/'docs/research/HIST-001-capability-matrix.yaml').read_text())['capabilities'])==17
adrs=list((R/'docs/decisions').glob('ADR-HIST-001-*.md'));assert len(adrs)==10
for p in adrs:
 rel=str(p.relative_to(R));old=subprocess.check_output(['git','show',f'{base}:{rel}'],cwd=R).decode()
 assert old==p.read_text() and 'PROPOSED' in old
 marker=f'<!-- BEGIN VERBATIM:{rel} -->\n````markdown\n'
 assert index.split(marker,1)[1].split(f'````\n<!-- END VERBATIM:{rel} -->',1)[0]==old
contract='docs/research/HIST-001-P0-01-只读知识对账契约草案.md';body=(R/contract).read_text()
marker=f'<!-- BEGIN VERBATIM:{contract} -->\n````markdown\n'
assert index.split(marker,1)[1].split(f'````\n<!-- END VERBATIM:{contract} -->',1)[0]==body
assert hashlib.sha256(body.encode()).hexdigest() in index
examples=re.findall(r'```json\n(.*?)\n```',body,re.S);assert len(examples)==1
example=json.loads(examples[0]);assert example['report_version']=='p0-01-draft-2'
assert {'run_id','input_digest','options_digest','semantic_digest','scanner_commit','contract_sha256','checks','errors'}<=example.keys()
sc=yaml.safe_load((OUT/'p0-01-scenarios.yaml').read_text());assert sc['status']=='DESIGN_ONLY_NOT_EXECUTED'
assert len(sc['cases'])==33 and len({x['case_id'] for x in sc['cases']})==33
assert {x['acceptance_id'] for x in sc['cases']}=={f'AC-{n:02}' for n in range(1,20)}
assert all(x['expected']['scanner_writes']==0 for x in sc['cases'])
assert next(x for x in sc['cases'] if x['case_id']=='AC-18-changed-during')['expected']['snapshot_unchanged'] is False
review=(R/'docs/decisions/HIST-001-ADR评审意见.md').read_text()
assert len(re.findall(r'^## ADR-HIST-001-\d\d：',review,re.M))==10
verdicts=re.findall(r'建议结论：\*\*(.*?)\*\*',review)
assert verdicts.count('建议接受')==2 and verdicts.count('建议修改后接受')==6 and verdicts.count('建议暂缓')==2
results=json.loads((OUT/'commands.json').read_text());assert all(x['exit_code']==0 for x in results)
actual={x['id']:x for x in results}
assert 'Ran 15 tests' in actual['current-15']['stderr'] and '49 passed' in actual['historical-49']['stdout']
assert re.search(r'tests/test_contracts.py:\s*21',actual['collect-26']['stdout'])
assert re.search(r'tests/test_runtime.py:\s*5',actual['collect-26']['stdout'])
for name in ['sqlite-readonly-result.json','knowledge-boundary-result.json']:
 assert json.loads((OUT/name).read_text())['exit_code']==0
scope=subprocess.run(['git','diff',base,'--','src','tests','scripts','pyproject.toml','.github','AGENTS.md','CONTEXT.md','docs/contracts','docs/decisions/ADR-HIST-001-*'],cwd=R,capture_output=True,text=True,check=True)
assert not scope.stdout,'Core/old ADR/contract unexpectedly changed'
subprocess.run(['git','diff','--check'],cwd=R,check=True)
result=dict(result='PASS_ARTIFACT_CHECKS_ONLY',exit_code=0,source_symbol_test_refs=reference_count,capabilities=17,original_adrs_unchanged=10,adr_recommendations={'accept':2,'modify':6,'defer':2},acceptance_families=19,designed_scenarios=33,p0_scanner_implemented=False,p0_acceptance_executed=False,core_contract_original_adrs_changed=False,contract_sha256=hashlib.sha256(body.encode()).hexdigest())
(OUT/'review-check-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
