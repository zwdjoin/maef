#!/usr/bin/env python3
"""Read-only independent integrity checks for r2 evidence."""
from pathlib import Path
import hashlib, json, subprocess, sys
root=Path(__file__).resolve().parent
manifest=json.loads((root/'fixture-manifest.json').read_text())['fixtures']
result={'revision':'r2','checks':[],'valid':True}
def check(name, ok, detail):
 result['checks'].append({'name':name,'pass':bool(ok),'detail':detail})
 if not ok: result['valid']=False
for fixture, info in manifest.items():
 initial=info['initial_commit']
 for group in ('baseline','maef'):
  d=root/'runs'/group/fixture
  if group=='baseline': init=(d/'initial.sha').read_text().strip(); final=(d/'final.sha').read_text().strip(); final_exit=(d/'final.exit').read_text().strip(); logs=d/'capture-audit'
  else:
   init=json.loads((d/'capture-audit'/('baseline-rerun.audit.json' if fixture=='F06-regression' else 'baseline-rerun.audit.json')).read_text())['source_head_before_test']
   final=(d/'capture-audit'/'final-commit.sha').read_text().strip(); final_exit=(d/'capture-audit'/'final-test.exitcode').read_text().strip(); logs=d/'capture-audit'
  check(f'{group}/{fixture}/initial_sha',init==initial,f'{init} expected {initial}')
  check(f'{group}/{fixture}/final_test',final_exit=='0',f'final={final} exit={final_exit}')
  # Verify every normalized patch advertised in audit metadata.
  for j in logs.glob('*.json'):
   if j.name in ('normalization.json',):
    for item in json.loads(j.read_text()):
     p=logs/item['normalized_patch']; actual=hashlib.sha256(p.read_bytes()).hexdigest()
     check(f'{group}/{fixture}/{p.name}/sha256',actual==item['normalized_sha256'],actual)
   elif j.name.endswith('.audit.json'):
    item=json.loads(j.read_text()); p=Path(item['normalized_artifact']); actual=hashlib.sha256(p.read_bytes()).hexdigest()
    check(f'{group}/{fixture}/{p.name}/sha256',actual==item['normalized_sha256'],actual)
  # Check fixture run repo current commit and final test pin where paths are present.
  run=Path('/tmp/maef-r2-runs')/group/fixture
  if run.exists():
   got=subprocess.check_output(['git','-C',str(run),'rev-parse','HEAD'],text=True).strip()
   check(f'{group}/{fixture}/run_repo_head',got==final,f'{got} expected {final}')
   paths=subprocess.check_output(['git','-C',str(run),'diff-tree','--no-commit-id','--name-only','-r',final],text=True).splitlines()
   check(f'{group}/{fixture}/committed_paths',paths==['app.py'],str(paths))
json_path=root/'reports'/'independent-validation.json'
json_path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
sys.exit(0 if result['valid'] else 1)
