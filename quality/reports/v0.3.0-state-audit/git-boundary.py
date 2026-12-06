import json,subprocess,tempfile
from pathlib import Path

def git(repo,*args,check=True): return subprocess.run(['git','-C',str(repo),*args],text=True,capture_output=True,check=check)
with tempfile.TemporaryDirectory(prefix='maef-v03-git-boundary-') as td:
 p=Path(td); bare=p/'remote.git'; seed=p/'seed'; a=p/'a'; b=p/'b'; c=p/'c'; e=p/'d'
 subprocess.run(['git','init','--bare',str(bare)],check=True,capture_output=True)
 subprocess.run(['git','init','-b','main',str(seed)],check=True,capture_output=True)
 git(seed,'config','user.name','MAEF experiment');git(seed,'config','user.email','maef@example.invalid')
 (seed/'.maef').mkdir();(seed/'.maef/progress.json').write_text(json.dumps({'revision':1,'tasks':{'A':{'status':'READY'},'B':{'status':'READY'}}},sort_keys=True)+'\n')
 git(seed,'add','.');git(seed,'commit','-m','base');git(seed,'remote','add','origin',str(bare));git(seed,'push','-u','origin','main')
 subprocess.run(['git','--git-dir',str(bare),'symbolic-ref','HEAD','refs/heads/main'],check=True,capture_output=True)
 git(seed,'worktree','add','-b','experiment/a',str(a),'main');git(seed,'worktree','add','-b','experiment/b',str(b),'main')
 # Whole-ledger concurrent edits conflict at merge.
 da=json.loads((a/'.maef/progress.json').read_text());db=json.loads((b/'.maef/progress.json').read_text());da['revision']=2;da['tasks']['A']['status']='IN_PROGRESS';db['revision']=2;db['tasks']['B']['status']='IN_PROGRESS'
 (a/'.maef/progress.json').write_text(json.dumps(da,sort_keys=True)+'\n');(b/'.maef/progress.json').write_text(json.dumps(db,sort_keys=True)+'\n')
 for r,msg in ((a,'A update'),(b,'B update')): git(r,'add','.maef/progress.json');git(r,'commit','-m',msg)
 merge=git(a,'merge','--no-edit','b',check=False) if False else None
 # Merge branch B into A via its commit SHA (the worktree branch is not called b).
 bsha=git(b,'rev-parse','HEAD').stdout.strip(); m=git(a,'merge','--no-edit',bsha,check=False)
 whole_conflict=m.returncode!=0; git(a,'merge','--abort',check=False)
 # Per-task experiment starts from independent worktrees at the common base.
 git(seed,'worktree','add','-b','experiment/c',str(c),'main');git(seed,'worktree','add','-b','experiment/d',str(e),'main')
 (c/'.maef/tasks').mkdir();(e/'.maef/tasks').mkdir()
 (c/'.maef/tasks/A.json').write_text('{"revision":2,"status":"IN_PROGRESS"}\n');(e/'.maef/tasks/B.json').write_text('{"revision":2,"status":"IN_PROGRESS"}\n')
 for r in (c,e): git(r,'add','.maef/tasks');git(r,'commit','-m','independent task record')
 btask=git(e,'rev-parse','HEAD').stdout.strip(); mt=git(c,'merge','--no-edit',btask,check=False); task_clean=mt.returncode==0
 # Model one shared Git ref as a compare-and-swap lease register.
 base=git(seed,'rev-parse','main').stdout.strip();subprocess.run(['git','--git-dir',str(bare),'update-ref','refs/heads/maef-state',base],check=True,capture_output=True)
 for r,name,owner in ((c,'claim/a','worker-a'),(e,'claim/b','worker-b')):
  git(r,'checkout','-b',name,base);(r/'.maef/tasks').mkdir(exist_ok=True);(r/'.maef/tasks/T.json').write_text(json.dumps({'task':'T','fence':1,'owner':owner,'status':'LEASED'})+'\n');git(r,'add','.maef/tasks/T.json');git(r,'commit','-m','claim same task')
 claim_a=git(c,'push','origin','HEAD:refs/heads/maef-state',check=False);claim_b=git(e,'push','origin','HEAD:refs/heads/maef-state',check=False)
 cas={'first_push_exit':claim_a.returncode,'second_competing_push_exit':claim_b.returncode,'second_rejected_non_fast_forward':claim_b.returncode!=0}
 # Observe separate local ignored-runtime locations in two independent worktrees.
 (c/'.maef/runtime').mkdir(exist_ok=True);(e/'.maef/runtime').mkdir(exist_ok=True)
 (c/'.maef/runtime/state.sqlite3').write_text('local-C');(e/'.maef/runtime/state.sqlite3').write_text('local-D')
 print(json.dumps({'worktrees':[str(a),str(b)],'global_progress_same_file_merge_conflict':whole_conflict,'global_merge_exit':m.returncode,'task_files_independent_edit_merge_clean':task_clean,'task_files_merge_exit':mt.returncode,'shared_ref_claim_cas':cas,'sqlite_paths_distinct':str(c/'.maef/runtime/state.sqlite3')!=str(e/'.maef/runtime/state.sqlite3'),'sqlite_runtime_contents':[ (c/'.maef/runtime/state.sqlite3').read_text(),(e/'.maef/runtime/state.sqlite3').read_text()],'interpretation':'Two Git worktrees have separate ignored local SQLite files. Current single progress ledger causes a merge conflict when two branches change separate task fields because both rewrite the whole snapshot. A task-file layout can reduce disjoint-task merge conflicts but same-task edits still need revision checking and explicit conflict handling.'},indent=2))
