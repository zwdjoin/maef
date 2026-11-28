#!/usr/bin/env python3
"""Project-local multi-agent task engine. Python stdlib; auditable policy, no LLM dependency."""
import argparse, datetime as dt, hashlib, json, os, pathlib, re, subprocess, sys, uuid, statistics, contextlib, time

STATES=('NEW','READY','DESIGNED','IMPLEMENTED','VERIFIED','REVIEWED','MERGED','ACCEPTED','BLOCKED','WAITING_APPROVAL','REWORK_REQUIRED')
NORMAL={'NEW':'READY','READY':'DESIGNED','DESIGNED':'IMPLEMENTED','IMPLEMENTED':'VERIFIED','VERIFIED':'REVIEWED','REVIEWED':'MERGED','MERGED':'ACCEPTED'}
ROLES={'READY':'requirements','DESIGNED':'architect','IMPLEMENTED':'developer','VERIFIED':'tester','REVIEWED':'reviewer','MERGED':'integration','ACCEPTED':'integration'}
EVIDENCE={'READY':['requirements','acceptance'], 'DESIGNED':['design'], 'IMPLEMENTED':['commit','build'], 'VERIFIED':['test'], 'REVIEWED':['review'], 'MERGED':['merge_commit','integration'], 'ACCEPTED':['acceptance_report']}
REQUIRED_APPROVAL={'READY':'requirements','DESIGNED':'design','MERGED':'merge','ACCEPTED':'acceptance'}
TASK_RE=re.compile(r'^TASK-[A-Za-z0-9_-]+$')

def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,path)
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def root_of(arg):
    p=pathlib.Path(arg).resolve()
    if not (p/'.multi-agent/project.json').is_file():raise ValueError('missing .multi-agent/project.json')
    return p
def confined(root,value):
    p=(root/value).resolve() if not pathlib.Path(value).is_absolute() else pathlib.Path(value).resolve()
    if not p.is_relative_to(root):raise ValueError('evidence path outside project')
    return p

def event(root,task,agent,action,details):
    record={'event_id':uuid.uuid4().hex,'timestamp':now(),'project':load(root/'.multi-agent/project.json')['project']['id'], 'task_id':task,'agent':agent,'action':action,'details':details}
    path=root/'logs/agents/events.jsonl';path.parent.mkdir(parents=True,exist_ok=True)
    # Each append is a single write; flock prevents multi-process interleaving on POSIX.
    with path.open('a',encoding='utf-8') as f:
        if os.name=='posix':
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX)
        f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        if os.name=='posix':fcntl.flock(f.fileno(),fcntl.LOCK_UN)
    return record

def taskfile(root,task):
    if not TASK_RE.fullmatch(task):raise ValueError('invalid TASK id')
    return root/'tasks/records'/f'{task}.json'

@contextlib.contextmanager
def mutex(root, task):
    """POSIX advisory locks, one per task, guarding read-modify-write across CLI calls."""
    import fcntl
    lock=root/'.multi-agent/runtime/locks'/f'{task}.lock'
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open('a+') as fp:
        fcntl.flock(fp.fileno(),fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(fp.fileno(),fcntl.LOCK_UN)

def create(root,task,requirements,scope):
    f=taskfile(root,task)
    if f.exists():raise ValueError('task already exists')
    if not requirements:raise ValueError('requirements required')
    data={'id':task,'status':'NEW','requirements':requirements,'requirements_version':'v1','write_scope':scope,'evidence':{},'approvals':{},'history':[],'rework_count':0,'revision':0,'created_at':now(),'completed_at':None,'defects':[]}
    dump(f,data);event(root,task,'orchestrator','task_created',{'requirements':requirements,'write_scope':scope});print(task)

def transition(root,task,target,actor,agent,evidence,approval,reason,expected_revision=None):
    f=taskfile(root,task);d=load(f);old=d['status']
    if expected_revision is not None and d.get('revision',0)!=expected_revision:raise ValueError('revision conflict: reload task')
    if target not in STATES:raise ValueError('invalid state')
    if actor=='orchestrator' and target not in ('BLOCKED','WAITING_APPROVAL','REWORK_REQUIRED'):raise ValueError('orchestrator may coordinate only, not certify gates')
    if target in ('BLOCKED','WAITING_APPROVAL','REWORK_REQUIRED'):
        if not reason:raise ValueError('reason required')
    elif old in ('BLOCKED','WAITING_APPROVAL','REWORK_REQUIRED'):
        if target!='READY' or not reason:raise ValueError('recovery only to READY with reason')
    elif NORMAL.get(old)!=target:raise ValueError(f'illegal transition {old}->{target}')
    if target in ROLES and agent!=ROLES[target]:raise ValueError(f'{target} requires agent {ROLES[target]}')
    for item in evidence:
        k,sep,p=item.partition('=')
        if not sep or not k or not p:raise ValueError('evidence KEY=RELATIVE_PATH')
        fp=confined(root,p)
        if not fp.is_file() or fp.stat().st_size==0:raise ValueError(f'evidence missing/empty: {p}')
        d['evidence'][k]=p
    if approval:
        name,sep,approver=approval.partition('=')
        if not sep or not approver or approver.lower() in ('agent','auto','orchestrator'):raise ValueError('approval NAME=HUMAN_IDENTIFIER required')
        d['approvals'][name]={'by':approver,'at':now()}
    if target in EVIDENCE:
        for k in EVIDENCE[target]:
            p=d['evidence'].get(k)
            if not p or not confined(root,p).is_file():raise ValueError(f'missing evidence {k}')
        if target in ('READY','DESIGNED','IMPLEMENTED') and not d.get('requirements_version'):raise ValueError('requirements version missing')
        # Human approval is mandatory for explicitly high-impact transitions.
        if target in ('MERGED','ACCEPTED') and REQUIRED_APPROVAL[target] not in d['approvals']:
            raise ValueError(f'human approval required: {REQUIRED_APPROVAL[target]}')
    if target=='REWORK_REQUIRED':d['rework_count']+=1
    d['status']=target
    if target=='ACCEPTED':d['completed_at']=now()
    d['revision']=d.get('revision',0)+1
    d['history'].append({'from':old,'to':target,'timestamp':now(),'actor':actor,'agent':agent,'reason':reason})
    dump(f,d);event(root,task,agent,'transition',{'from':old,'to':target,'actor':actor,'reason':reason,'evidence':evidence,'approval':approval});print(old,'->',target)

def run(root,task,agent,command):
    if not taskfile(root,task).exists():raise ValueError('task missing')
    if agent=='orchestrator':raise ValueError('orchestrator cannot run engineering commands')
    start=now();proc=subprocess.run(command,cwd=root,capture_output=True,text=True,check=False)
    rid=uuid.uuid4().hex[:12];out=root/'reports/commands'/f'{task}-{rid}.log';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('COMMAND: '+repr(command)+'\nSTART: '+start+'\nEND: '+now()+'\nEXIT: '+str(proc.returncode)+'\n\nSTDOUT:\n'+proc.stdout+'\nSTDERR:\n'+proc.stderr,encoding='utf-8')
    event(root,task,agent,'command',{'argv':command,'exit_code':proc.returncode,'report':str(out.relative_to(root))})
    print(str(out.relative_to(root)));return proc.returncode

def git(root,*argv,check=True):return subprocess.run(['git','-C',str(root),*argv],capture_output=True,text=True,check=check)
def worktree_create(root,task,base):
    d=load(taskfile(root,task))
    if d['status'] not in ('READY','DESIGNED','REWORK_REQUIRED'):raise ValueError('task not ready for development')
    if not d['write_scope']:raise ValueError('write_scope required')
    repo=git(root,'rev-parse','--show-toplevel').stdout.strip()
    if pathlib.Path(repo).resolve()!=root:raise ValueError('project must be git toplevel')
    if git(root,'status','--porcelain').stdout.strip():raise ValueError('main worktree dirty')
    name='agent/'+task.lower();dest=root.parent/(root.name+'-worktrees')/task
    if dest.exists():raise ValueError('worktree exists')
    # Branch starts from an explicitly supplied ref. Never auto-merge.
    subprocess.run(['git','-C',str(root),'worktree','add','-b',name,str(dest),base],check=True)
    event(root,task,'orchestrator','worktree_create',{'branch':name,'path':str(dest),'base':base,'write_scope':d['write_scope']});print(dest)

def worktree_check(root,task,base):
    d=load(taskfile(root,task));branch='agent/'+task.lower()
    result=git(root,'diff','--name-only','--diff-filter=ACMR',f'{base}...{branch}')
    if result.returncode:raise ValueError('cannot compare branch; fetch branch and base')
    import fnmatch
    changed=[s for s in result.stdout.splitlines() if s]
    bad=[p for p in changed if not any(fnmatch.fnmatch(p,pattern) for pattern in d['write_scope'])]
    event(root,task,'integration','scope_check',{'changed':changed,'violations':bad,'base':base})
    if bad:raise ValueError('write scope violation: '+', '.join(bad))
    print('scope PASS',len(changed),'files')

def worktree_remove(root,task,force=False):
    """Refuse removal of dirty worktrees and unmerged branches; never delete branch automatically."""
    dest=root.parent/(root.name+'-worktrees')/task
    if not dest.is_dir():raise ValueError('worktree absent')
    path=git(dest,'rev-parse','--show-toplevel').stdout.strip()
    if pathlib.Path(path).resolve()!=dest.resolve():raise ValueError('unexpected worktree target')
    dirty=git(dest,'status','--porcelain').stdout.strip()
    if dirty:raise ValueError('worktree dirty; commit or stash changes first')
    if not force:
        d=load(taskfile(root,task))
        if d['status'] not in ('MERGED','ACCEPTED'):raise ValueError('task not merged/accepted; use explicit --force')
    subprocess.run(['git','-C',str(root),'worktree','remove',str(dest)],check=True)
    event(root,task,'orchestrator','worktree_remove',{'path':str(dest),'force':force})
    print('worktree removed (branch retained)')

def quality(root,require_accepted=False):
    issues=[];count=0
    for f in sorted((root/'tasks/records').glob('TASK-*.json')):
        count+=1
        try:
            d=load(f)
            if d['status'] not in STATES:issues.append(f'{f.name}: invalid status')
            if d['status'] in ('BLOCKED','REWORK_REQUIRED'):issues.append(f'{f.name}: blocking status {d["status"]}')
            if require_accepted and d['status']!='ACCEPTED':issues.append(f'{f.name}: not accepted')
            rank=list(NORMAL.keys())+['ACCEPTED']
            if d['status'] in rank:
                i=rank.index(d['status'])
                for state in rank[:i+1]:
                    for k in EVIDENCE.get(state,[]):
                        p=d.get('evidence',{}).get(k)
                        if not p or not confined(root,p).is_file() or not confined(root,p).stat().st_size:issues.append(f'{f.name}: missing evidence {k}')
                for state in ('MERGED','ACCEPTED'):
                    if state in rank[:i+1] and REQUIRED_APPROVAL[state] not in d.get('approvals',{}):issues.append(f'{f.name}: missing human approval {state}')
        except Exception as exc:issues.append(f'{f.name}: {exc}')
    if issues:
        print('QUALITY FAIL:\n'+'\n'.join(issues),file=sys.stderr);return 1
    print('QUALITY PASS',count,'tasks');return 0

def metrics(root):
    """Compute measurable KPIs from task records; exclude immature cohorts."""
    today=dt.datetime.now(dt.timezone.utc)
    tasks=[load(f) for f in (root/'tasks/records').glob('TASK-*.json')]
    inspected=sum(int(t.get('requirements_inspected',0)) for t in tasks)
    rejected=sum(int(t.get('requirements_rejected',0)) for t in tasks)
    def cohort(days):
        result=[]
        for t in tasks:
            value=t.get('completed_at')
            if value and (today-dt.datetime.fromisoformat(value)).total_seconds()>=days*86400:result.append(t)
        return result
    c14=cohort(14);c30=cohort(30)
    # Source-linked observations; only human/CI-confirmed classifications count.
    obs_path=root/'logs/agents/observations.jsonl'
    observations=[]
    if obs_path.exists():
        for line in obs_path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                ob=json.loads(line)
                if ob.get('classification') in ('human','ci') and any(t['id']==ob.get('task') for t in tasks):
                    observations.append(ob)
    deviations={(o['task'],o['source_url']) for o in observations if o['kind']=='requirement_deviation'}
    checked={(o['task'],o['source_url']) for o in observations if o['kind']=='requirement_checked'}
    observed_rework={o['task'] for o in observations if o['kind']=='rework'}
    observed_regression={o['task'] for o in observations if o['kind']=='regression'}
    # Logs take precedence only when they provide an independently recorded denominator.
    if checked:
        inspected=len(checked | deviations)
        rejected=len(deviations)
    reworks=sum(t.get('rework_count',0)>0 or t['id'] in observed_rework for t in c14)
    regressions=sum(any(x.get('regression') for x in t.get('defects',[])) or t['id'] in observed_regression for t in c30)
    lead=[(dt.datetime.fromisoformat(t['completed_at'])-dt.datetime.fromisoformat(t['created_at'])).total_seconds()/3600 for t in tasks if t.get('completed_at')]
    lead.sort()
    def pct(p):
        if not lead:return None
        index=(len(lead)-1)*p;lo=int(index);hi=min(lo+1,len(lead)-1)
        return round(lead[lo]+(lead[hi]-lead[lo])*(index-lo),2)
    return {'generated_at':now(), 'requirements_deviation':{'numerator':rejected,'denominator':inspected,'rate':round(rejected/inspected,4) if inspected else None},'rework_14d':{'numerator':reworks,'denominator':len(c14),'rate':round(reworks/len(c14),4) if c14 else None},'regression_30d':{'numerator':regressions,'denominator':len(c30),'rate':round(regressions/len(c30),4) if c30 else None},'lead_time_hours':{'count':len(lead),'p50':pct(.5),'p90':pct(.9)}}

def main():
    ap=argparse.ArgumentParser(description='Codex multi-agent task engine')
    ap.add_argument('--project',default='.')
    sub=ap.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('create');p.add_argument('task');p.add_argument('--requirement',action='append',required=True);p.add_argument('--scope',action='append',default=[])
    p=sub.add_parser('transition');p.add_argument('task');p.add_argument('state');p.add_argument('--actor',default='subagent');p.add_argument('--agent',required=True);p.add_argument('--evidence',action='append',default=[]);p.add_argument('--approval');p.add_argument('--reason',default='');p.add_argument('--expected-revision',type=int)
    p=sub.add_parser('run');p.add_argument('task');p.add_argument('--agent',required=True);p.add_argument('command',nargs=argparse.REMAINDER)
    p=sub.add_parser('worktree-create');p.add_argument('task');p.add_argument('--base',default='HEAD')
    p=sub.add_parser('worktree-check');p.add_argument('task');p.add_argument('--base',required=True)
    p=sub.add_parser('worktree-remove');p.add_argument('task');p.add_argument('--force',action='store_true')
    p=sub.add_parser('quality');p.add_argument('--require-accepted',action='store_true')
    p=sub.add_parser('metrics')
    a=ap.parse_args()
    try:
        root=root_of(a.project)
        if a.cmd=='create':
            with mutex(root,a.task):create(root,a.task,a.requirement,a.scope)
        elif a.cmd=='transition':
            with mutex(root,a.task):transition(root,a.task,a.state,a.actor,a.agent,a.evidence,a.approval,a.reason,a.expected_revision)
        elif a.cmd=='run':
            command=a.command[1:] if a.command and a.command[0]=='--' else a.command
            if not command:raise ValueError('command missing')
            return run(root,a.task,a.agent,command)
        elif a.cmd=='worktree-create':worktree_create(root,a.task,a.base)
        elif a.cmd=='worktree-check':worktree_check(root,a.task,a.base)
        elif a.cmd=='worktree-remove':
            with mutex(root,a.task):worktree_remove(root,a.task,a.force)
        elif a.cmd=='quality':return quality(root,a.require_accepted)
        elif a.cmd=='metrics':print(json.dumps(metrics(root),ensure_ascii=False,indent=2))
    except (ValueError,FileNotFoundError,subprocess.CalledProcessError) as e:
        print('ERROR:',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
