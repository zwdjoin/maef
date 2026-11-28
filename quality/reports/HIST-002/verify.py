"""Validate complete historical asset accounting without executing historical code."""
from pathlib import Path
import collections,hashlib,json,subprocess,zipfile
import yaml
O=Path(__file__).resolve().parent;R=O.parents[2]
packages=json.loads((O/'packages.json').read_text());members=json.loads((O/'members.json').read_text());sem=json.loads((O/'semantic-index.json').read_text());rels=json.loads((O/'package-relations.json').read_text());matrix=yaml.safe_load((R/'docs/research/HIST-002-能力对照矩阵.yaml').read_text())
assert len(packages)==6 and len(members)==389 and len(sem)==389
assert len({x['asset_id'] for x in members})==389
assert len({x['sha256'] for x in members})==200
assert all(x['read_status']=='FULL_UTF8' and x.get('capability_ids') for x in members)
assert all(x['format_read']=='PASS_FULL_TEXT_PARSE_OR_READ' for x in sem)
assert set(x.name for x in Path('/Users/zwd/work/project/attach').iterdir())=={Path(p['path']).name for p in packages}
for pkg in packages:
 raw=Path(pkg['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==pkg['sha256']
 with zipfile.ZipFile(pkg['path']) as z:
  assert z.testzip() is None
  expected=[r for r in members if r['package_id']==pkg['package_id']]
  assert len([i for i in z.infolist() if not i.is_dir()])==len(expected)==pkg['members']
  for r in expected:
   b=z.read(r['member']);assert len(b)==r['size'] and hashlib.sha256(b).hexdigest()==r['sha256']
assert len(rels)==15
fix=next(x for x in rels if x['a']=='H2-A01' and x['b']=='H2-A02')
assert fix['relation']=='B_EXACT_SUBSET_OF_A' and len(fix['same_logical_path_and_bytes'])==141
assert set(fix['only_a'])=={'setup.py','INSTALL_TROUBLESHOOTING.md'}
v=next(x for x in rels if x['a']=='H2-A05' and x['b']=='H2-A06')
assert len(v['changed_same_path'])==6 and len(v['only_a'])==30 and len(v['only_b'])==12
caps=matrix['capabilities'];assert len(caps)==30
ids={r['asset_id']:r for r in members};capids={c['capability_id'] for c in caps}
for c in caps:
 assert c['approval_status']=='UNCHANGED_NOT_APPROVED_BY_HIST002'
 for a in c['historical_assets']:
  assert a['asset_id'] in ids and ids[a['asset_id']]['sha256']==a['sha256'] and ids[a['asset_id']]['member']==a['member']
for r in members:assert set(r['capability_ids'])<=capids
ledger=(R/'docs/research/HIST-002-全量文件台账.md').read_text();assert all(r['asset_id'] in ledger and r['sha256'][:16] in ledger for r in members)
base=matrix['comparison_commit']
scope=subprocess.run(['git','diff',base,'--','src','tests','scripts','pyproject.toml','.github','AGENTS.md','docs/contracts','docs/decisions/ADR-HIST-001-*','docs/research/HIST-001-P0-01-只读知识对账契约草案.md'],cwd=R,text=True,capture_output=True,check=True)
assert not scope.stdout,'core/old contract or approval record changed'
subprocess.run(['git','diff','--check'],cwd=R,check=True)
result=dict(status='PASS_ACCOUNTING_CHECKS',comparison_commit=base,packages=6,full_members_read=389,unique_content=200,uncompressed_member_bytes=sum(p['uncompressed_bytes'] for p in packages),utf8_members=389,package_pairs=15,capability_groups=30,all_members_traced=True,source_archives_unchanged=True,history_programs_executed=False,history_tests_executed=False,core_and_approval_artifacts_unchanged=True,priority='restore originals and baseline before EVID-04/new core development')
(O/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
