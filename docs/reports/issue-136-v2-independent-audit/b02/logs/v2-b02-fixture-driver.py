import hashlib,json,subprocess,shutil
from pathlib import Path
base=Path('/tmp/maef-v2-b02'); report=Path('/workspace/maef/docs/reports/issue-136-v2-independent-audit/b02')
cli='/tmp/maef-v2-a-runtime/venv/bin/maef'; marker='TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE'
shutil.rmtree(base,ignore_errors=True); base.mkdir()
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def project_files(p): return {str(x.relative_to(p)):sha(x) for x in sorted(p.rglob('*')) if x.is_file() and '.git' not in x.parts}
for rid,status in [('R1','PROPOSED'),('R2','AUTHORIZED'),('R3','REVOKED')]:
  fixture_id='B02-'+rid; fx=report/'fixtures'/f'{fixture_id}.json'; spec={'marker':marker,'fixture_id':fixture_id,'change_status':status,'task_stage':'READY','dependencies':[],'verification_inputs':[],'required_tests':[]}; fx.write_text(json.dumps(spec,indent=2)+'\n')
  p=base/fixture_id; p.mkdir(); subprocess.run(['git','init','-b','main',str(p)],check=True,capture_output=True); subprocess.run(['git','-C',str(p),'config','user.name','MAEF fixture'],check=True); subprocess.run(['git','-C',str(p),'config','user.email','fixture@example.invalid'],check=True)
  (p/'src').mkdir(); (p/'src/app.py').write_text('fixture\n'); subprocess.run(['git','-C',str(p),'add','.'],check=True,capture_output=True); subprocess.run(['git','-C',str(p),'-c','commit.gpgsign=false','commit','-m','fixture'],check=True,capture_output=True); commit=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
  snap={'changes':{'CHG-1':{'title':'Authorized state comparison fixture','source_ref':'fixture only','status':status}},'tasks':{'TASK-1':{'title':'Ready fixture task','change_ids':['CHG-1'],'dependencies':[],'allowed_paths':['src/*'],'owner':'fixture','run_id':'fixture-run','stage':'READY','implementation_commit':None,'required_tests':[],'verification_inputs':[]}},'tests':{},'checkpoint':None}
  si=report/'fixtures'/f'{fixture_id}-snapshot.json'; si.write_text(json.dumps(snap,indent=2)+'\n')
  log=report/'logs'/f'{fixture_id}.log'; log.write_text(f'fixture_id={fixture_id}\nfixture_sha256={sha(fx)}\nsnapshot_sha256={sha(si)}\nsource_commit=756d72cb667af8b8c357be159cb9547ddbd0392e\nproject={p}\n')
  def run(args):
    q=subprocess.run(args,text=True,capture_output=True)
    with log.open('a') as f: f.write('$ '+' '.join(map(str,args))+'\nEXIT '+str(q.returncode)+'\nSTDOUT\n'+q.stdout+'\nSTDERR\n'+q.stderr+'\n')
    return q
  run([cli,'progress','init','--project',str(p),'--project-id','fixture','--schema-version','2'])
  before=project_files(p); bsha=sha(p/'.maef/progress.json'); gitb=subprocess.check_output(['git','-C',str(p),'status','--porcelain=v1'],text=True)
  (report/'logs'/f'{fixture_id}-before.json').write_text(json.dumps({'files':before,'ledger_sha256':bsha,'git_status':gitb},indent=2)+'\n')
  q=run([cli,'progress','record','--project',str(p),'--input',str(si),'--expected-revision','0','--note','authorization fixture'])
  qb=project_files(p); qbs=sha(p/'.maef/progress.json'); qbg=subprocess.check_output(['git','-C',str(p),'status','--porcelain=v1'],text=True); (report/'logs'/f'{fixture_id}-query-before.json').write_text(json.dumps({'files':qb,'ledger_sha256':qbs,'git_status':qbg},indent=2)+'\n')
  run([cli,'progress','check','--project',str(p)]); run([cli,'progress','tasks','--project',str(p)])
  after=project_files(p); asha=sha(p/'.maef/progress.json'); gita=subprocess.check_output(['git','-C',str(p),'status','--porcelain=v1'],text=True)
  (report/'logs'/f'{fixture_id}-after.json').write_text(json.dumps({'files':after,'ledger_sha256':asha,'git_status':gita},indent=2)+'\n'); (report/'logs'/f'{fixture_id}-query-after.json').write_text(json.dumps({'files':after,'ledger_sha256':asha,'git_status':gita},indent=2)+'\n')
  with log.open('a') as f: f.write(f'record_exit={q.returncode}\nledger_before_sha256={bsha}\nledger_after_sha256={asha}\ngit_status_before={gitb!r}\ngit_status_after={gita!r}\n')
print('B02 fixtures and CLI experiments complete')
