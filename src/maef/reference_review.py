"""Explicit metadata-only review of project-owned deployment references."""
import copy
import json
import os
import subprocess
import re
import uuid
from pathlib import Path
from . import deployment as d
from .common import MAEFError

STATE = '.maef/deployments'

def _head(root):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1')
    def run(*args):
        r=subprocess.run(['git','-c','core.fsmonitor=false','-c','protocol.allow=never','-c',f'core.hooksPath={os.devnull}','-C',str(root),*args],env=env,text=True,capture_output=True,timeout=15)
        if r.returncode: raise MAEFError('Git只读查询失败')
        return r.stdout.strip()
    if Path(run('rev-parse','--show-toplevel')).resolve()!=root: raise MAEFError('必须使用Git根目录')
    sha=run('rev-parse','HEAD')
    if not re.fullmatch('[0-9a-f]{40}',sha): raise MAEFError('无效HEAD')
    return sha

def _pending(root, exclude=None):
    base=d._check_tree(root,STATE)
    if base.exists():
        for p in base.iterdir():
            if p.name==exclude: continue
            if p.is_symlink(): raise MAEFError('链接操作目录')
            if not p.is_dir(): continue
            raw=d._read(root,f'{STATE}/{p.name}/journal.json')
            if raw is None: raise MAEFError('存在未知部署操作；先对账')
            if json.loads(raw).get('state') not in ('complete','rolled_back'): raise MAEFError('存在未完成部署')

def plan(path, paths, evidence):
    root=d._root(path); _pending(root)
    raw=d._read(root,d.LOCK)
    if raw is None: raise MAEFError('尚未部署；请生成首次部署计划')
    lock=d._current_lock(root)
    if lock.get('profile')!='project-sidecar': raise MAEFError('仅支持project-sidecar')
    audit=d.audit(str(root))
    if any(x['status']!='CLEAN' for x in audit['managed']): raise MAEFError('受管文件漂移')
    refs=lock.get('external_references',{})
    if not paths or len(set(paths))!=len(paths) or any(x not in refs or refs[x].get('owner')!='project' for x in paths): raise MAEFError('未登记或重复引用')
    observed=d._external_references(root,'project-sidecar',refs)
    if any(observed[x]!=refs[x] for x in refs if x not in paths): raise MAEFError('存在未列引用变化')
    evidence=d._safe_rel(evidence)
    if evidence in (d.LOCK,'.maef/deploy.lock') or evidence==STATE or evidence.startswith(STATE+'/'): raise MAEFError('证据不得位于本操作可写元数据路径')
    eraw=d._read(root,evidence)
    if eraw is None: raise MAEFError('缺少复核证据')
    obj=dict(schema=1,project=str(root),head=_head(root),lock_sha256=d._sha(raw),paths=sorted(paths),evidence=evidence,evidence_sha256=d._sha(eraw),observed=observed,changes={x:dict(before=refs[x],after=observed[x]) for x in sorted(paths)})
    obj['plan_sha256']=d._sha(d._json(obj));return obj

def apply(path,plan_file):
    root=d._root(path); p=json.loads(Path(plan_file).read_text())
    if not isinstance(p,dict): raise MAEFError('计划必须是对象')
    claimed=p.pop('plan_sha256',None)
    if set(p)!={'schema','project','head','lock_sha256','paths','evidence','evidence_sha256','observed','changes'}: raise MAEFError('计划结构无效')
    if claimed!=d._sha(d._json(p)): raise MAEFError('计划摘要不匹配')
    fd=d._lock(root)
    try:
        base=d._check_tree(root,STATE)
        if base.exists():
            for folder in base.iterdir():
                if folder.is_symlink(): raise MAEFError('链接操作目录')
                if not folder.is_dir(): continue
                raw=d._read(root,f'{STATE}/{folder.name}/journal.json')
                if raw is None: raise MAEFError('未知部署操作；先对账')
                prior=json.loads(raw)
                if prior.get('kind')=='reference-review' and prior.get('plan',{}).get('plan_sha256')==claimed:
                    if prior.get('state')=='rolled_back': raise MAEFError('原操作已回滚；重新复核而非重放')
                    return _finish(root,prior,folder/'journal.json','resume')
        fresh=plan(str(root),p['paths'],p['evidence'])
        if fresh['plan_sha256']!=claimed: raise MAEFError('计划后状态变化')
        before=d._read(root,d.LOCK);obj=d._current_lock(root)
        for rel in p['paths']: obj['external_references'][rel]=p['observed'][rel]
        after=d._json(obj);op=uuid.uuid4().hex
        j=dict(schema=1,kind='reference-review',project=str(root),operation=op,state='prepared',plan=dict(p,plan_sha256=claimed),before=before.decode(),after=after.decode(),before_sha256=d._sha(before),after_sha256=d._sha(after))
        folder=d._check_tree(root,f'{STATE}/{op}');folder.mkdir(parents=True)
        _persist(folder/'journal.json',j)
        return _finish(root,j,folder/'journal.json','resume')
    finally: os.close(fd)

def _finish(root,j,jpath,action):
    if j.get('kind')!='reference-review' or j.get('project')!=str(root): raise MAEFError('操作不匹配')
    p=j['plan'];raw=d._read(root,d.LOCK)
    for side in ('before','after'):
        if d._sha(j[side].encode())!=j[side+'_sha256']: raise MAEFError('日志摘要不匹配')
    evidence=d._read(root,p['evidence'])
    if evidence is None or _head(root)!=p['head'] or d._sha(evidence)!=p['evidence_sha256'] or d._external_references(root,'project-sidecar',p['observed'])!=p['observed']: raise MAEFError('恢复前置状态变化')
    if any(x['status']!='CLEAN' for x in d.audit(str(root))['managed']): raise MAEFError('受管文件漂移')
    if raw not in (j['before'].encode(),j['after'].encode()): raise MAEFError('锁被外部修改；拒绝覆盖')
    target='after' if action=='resume' else 'before'
    target_path=d._check_tree(root,d.LOCK);tmp=jpath.parent/'lock.tmp'
    if tmp.is_symlink() or (tmp.exists() and (not tmp.is_file() or tmp.read_bytes() not in (j['before'].encode(),j['after'].encode()))):
        raise MAEFError('未知锁暂存结果；先对账')
    if raw!=j[target].encode():
        if tmp.exists() and tmp.read_bytes()!=j[target].encode(): raise MAEFError('暂存结果与恢复方向不匹配')
        if not tmp.exists():
            with tmp.open('xb') as f:
                f.write(j[target].encode());f.flush();os.fsync(f.fileno())
            d._fsync_dir(tmp.parent)
        os.replace(tmp,target_path);d._fsync_dir(target_path.parent)
    j['state']='complete' if action=='resume' else 'rolled_back';_persist(jpath,j)
    return dict(status=j['state'],operation=j['operation'],writes=[d.LOCK])

def recover(path,operation,action):
    if action not in ('resume','rollback'): raise MAEFError('无效恢复动作')
    if not operation.isalnum(): raise MAEFError('无效操作ID')
    root=d._root(path);fd=d._lock(root)
    try:
        p=d._check_tree(root,f'{STATE}/{operation}/journal.json');j=json.loads(p.read_text())
        if j.get('operation')!=operation: raise MAEFError('操作不匹配')
        return _finish(root,j,p,action)
    finally: os.close(fd)

# Journals are integrity-checked coordination metadata, not authenticated approvals.
def _validated(root, j):
    try:
        expected={'schema','kind','project','operation','state','plan','before','after','before_sha256','after_sha256'}
        if set(j)!=expected or j['schema']!=1 or j['kind']!='reference-review' or j['project']!=str(root) or j['state'] not in ('prepared','complete','rolled_back') or len(j['operation'])!=32 or any(c not in '0123456789abcdef' for c in j['operation']): raise ValueError()
        p=copy.deepcopy(j['plan']); digest=p.pop('plan_sha256')
        if digest!=d._sha(d._json(p)) or p['project']!=str(root): raise ValueError()
        before=json.loads(j['before']); after=json.loads(j['after'])
        if d._sha(j['before'].encode())!=j['before_sha256'] or d._sha(j['after'].encode())!=j['after_sha256'] or p['lock_sha256']!=j['before_sha256']: raise ValueError()
        if before.get('profile')!='project-sidecar' or not d._validate_external_references('project-sidecar',before.get('external_references')): raise ValueError()
        refs=before['external_references']; paths=p['paths']
        if not isinstance(paths,list) or not paths or len(set(paths))!=len(paths) or any(x not in refs or refs[x]['owner']!='project' for x in paths): raise ValueError()
        if set(p['observed'])!=set(refs) or not d._validate_external_references('project-sidecar',p['observed']): raise ValueError()
        if any(p['observed'][x]!=refs[x] for x in refs if x not in paths): raise ValueError()
        if p['changes']!={x:dict(before=refs[x],after=p['observed'][x]) for x in paths}: raise ValueError()
        wanted=copy.deepcopy(before)
        for x in paths: wanted['external_references'][x]=p['observed'][x]
        if after!=wanted or d._json(after).decode()!=j['after']: raise ValueError()
    except (KeyError,TypeError,ValueError,AttributeError) as exc:
        raise MAEFError('引用复核日志结构/写集无效；停止对账') from exc

_original_finish=_finish
def _finish(root,j,jpath,action):
    _validated(root,j)
    _pending(root,j['operation'])
    if j['state']=='rolled_back' and action=='resume': raise MAEFError('已回滚操作不可重放')
    return _original_finish(root,j,jpath,action)


def _boundary(function):
    def guarded(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except (KeyError, TypeError, AttributeError, ValueError, subprocess.SubprocessError, RuntimeError) as exc:
            raise MAEFError('引用复核输入或操作记录无效；停止并保留证据') from exc
    return guarded

plan = _boundary(plan)
apply = _boundary(apply)
recover = _boundary(recover)


def _persist(path, value):
    temporary=path.with_suffix('.tmp')
    if temporary.is_symlink(): raise MAEFError('链接journal暂存路径')
    if temporary.exists():
        if not temporary.is_file() or temporary.read_bytes()!=d._json(value): raise MAEFError('未知journal暂存结果；先对账')
        os.replace(temporary,path);d._fsync_dir(path.parent)
        return
    d._persist(path,value)
