"""Full static-format review and per-file reconciliation; never import historical modules."""
from pathlib import Path
import ast,collections,hashlib,json,tomllib
import yaml
O=Path(__file__).resolve().parent;R=O.parents[2]
rows=json.loads((O/'members.json').read_text());byid={x['asset_id']:x for x in rows};sem=[];checks=[]
for r in rows:
 p=Path(r['temporary_path']);text=p.read_text();suffix=p.suffix.lower()
 info=dict(asset_id=r['asset_id'],path=r['logical_path'],sha256=r['sha256'])
 try:
  if suffix=='.py':
   tree=ast.parse(text);info['tests']=[n.name for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')];info['symbols']=r.get('symbols',[])
  elif suffix=='.toml':
   obj=tomllib.loads(text);info['top_keys']=list(obj);info['declared_project']=obj.get('project',{});info['agent_profile_kind']='descriptive_only' if 'purpose' in obj else 'config_or_instructions'
  elif suffix=='.json':
   obj=json.loads(text);info['top_keys']=list(obj) if isinstance(obj,dict) else [];info['schema_id']=obj.get('$id') if isinstance(obj,dict) else None;info['required']=obj.get('required',[]) if isinstance(obj,dict) else [];info['properties']=list(obj.get('properties',{})) if isinstance(obj,dict) else []
  elif suffix in ('.yaml','.yml'):
   obj=yaml.safe_load(text);info['top_keys']=[str(k) for k in obj] if isinstance(obj,dict) else [];info['yaml_parser']='PyYAML safe_load; YAML1.1 on-key bool caveat, parse only'
  else:info['headings']=[dict(line=i+1,title=x) for i,x in enumerate(text.splitlines()) if x.startswith('#')]
  info['format_read']='PASS_FULL_TEXT_PARSE_OR_READ'
 except Exception as e:info['format_read']='PARSE_ERROR';info['error']=str(e)
 sem.append(info)
 r['incorporation_status']='SHARED_TRIVIAL_ENTRYPOINT_ONLY' if r['exact_current_paths'] else 'NOT_IMPORTED_AS_ORIGINAL_ARTIFACT'
 r['verification_status']='HIST001_MATCHED_SOURCE_EVIDENCE_NOT_NEW_RUN' if r['package_id'] in ('H2-A01','H2-A02') and r['logical_path'] not in ('setup.py','INSTALL_TROUBLESHOOTING.md') else 'ARTIFACT_PRESENT_STATIC_READ_RUNTIME_NOT_RUN'
( O/'members.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
(O/'semantic-index.json').write_text(json.dumps(sem,ensure_ascii=False,indent=2)+'\n')
summary=[]
for pid in sorted({x['package_id'] for x in rows}):
 rr=[x for x in rows if x['package_id']==pid];tt=[x for x in sem if x['asset_id'].startswith(pid+':')]
 summary.append(dict(package_id=pid,members=len(rr),unique_contents=len({x['sha256'] for x in rr}),python_files=sum(x['logical_path'].endswith('.py') for x in rr),test_functions=sum(len(x.get('tests',[])) for x in tt),parse_errors=[x['asset_id'] for x in tt if x['format_read']=='PARSE_ERROR'],categories=dict(collections.Counter(x['category'] for x in rr))))
(O/'structure-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
ledger=['# HIST-002 全量历史文件台账','',f'对照提交：3a7662abf17d6060a03a0462a18547914040c31c。六包389个原文件成员均保留独立ID；完整SHA256、原ZIP路径/member、CRC、符号和解析结果见quality/reports/HIST-002/members.json及semantic-index.json。','', '本台账只登记完整读取和追溯，不称源码已导入或运行验证通过。`未纳入原件`也可能与当前能力部分重叠，能力判断见HIST-002对照矩阵。']
for pid in sorted({x['package_id'] for x in rows}):
 ledger += ['',f'## {pid}','','| 资产ID | 原包内路径 | 类别 | SHA256前16位 | 当前原件纳入 |','|---|---|---|---|---|']
 for r in rows:
  if r['package_id']==pid:ledger.append(f"| {r['asset_id']} | `{r['member']}` | {r['category']} | `{r['sha256'][:16]}` | {'仅共享__main__入口' if r['exact_current_paths'] else '未纳入原件'} |")
(R/'docs/research/HIST-002-全量文件台账.md').write_text('\n'.join(ledger)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2));assert not any(x['parse_errors'] for x in summary)
