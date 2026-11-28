"""Independent local test gate + explicit signed review and integration proof.

Security: local test execution is NOT a sandbox; run trusted project tests only.
For untrusted CI use an isolated external CI verifier in later releases.
"""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from .contracts import digest
from .p2_schema import validate_p2
from .project import Project,ProjectError,git
from .governance import TrustStore,AuthorizationError,ApprovalVerifier
from .runners import GitWorkspace


def artifact_digest(workdir:Path,paths:list[str]|tuple[str,...])->str:
    data=[]
    for rel in sorted(set(paths)):
        original=workdir/rel
        if original.is_symlink():raise ProjectError('artifact symlink disallowed')
        path=original.resolve()
        if not path.is_relative_to(workdir.resolve()):raise ProjectError('artifact path escapes worktree')
        if path.is_file():
            data.append({'path':rel,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'mode':'file'})
        elif not path.exists():data.append({'path':rel,'mode':'deleted'})
        else:raise ProjectError('artifact is not a regular file')
    return digest(data)


class QualityGate:
    def __init__(self,project:Project,store,trust_file=None):
        self.project=project;self.store=store;self.trust_file=trust_file

    def candidate(self,eid:str)->dict:
        item=self.store.candidate(eid)
        if not item:raise ProjectError('review candidate missing')
        if item['runner_type']=='fake':raise ProjectError('fake runner cannot be accepted')
        if self.store.get(eid)['state']!='review':raise ProjectError('task is not in review')
        workdir=Path(item['worktree']).resolve()
        if not workdir.is_relative_to((self.project.runtime/'worktrees').resolve()):
            raise ProjectError('candidate worktree not under managed runtime')
        if not workdir.is_dir():raise ProjectError('candidate worktree missing')
        paths=json.loads(item['changed_paths_json'])
        if list(GitWorkspace.changed_paths(workdir))!=paths:
            raise ProjectError('candidate path set changed since runner completion')
        if artifact_digest(workdir,paths)!=item['artifact_digest']:
            raise ProjectError('candidate artifacts changed since runner completion')
        return item

    def run(self,eid:str, *,argv:list[str]|None=None,timeout:int=120)->dict:
        item=self.candidate(eid)
        task=self.project.validate_tasks()[self.store.get(eid)['task_id']]['definition']
        if task['kind'] in ('development','bugfix','integration') and not json.loads(item['changed_paths_json']):
            raise ProjectError('delivery task produced no code changes')
        # Gate commands are pinned by the operator's EXTERNAL trust store.
        # Project YAML and model output cannot weaken this gate.
        trust=TrustStore(self.trust_file,project_root=self.project.root)
        required=trust.data.get('quality_commands',{}).get(self.project.id)
        if not required or not isinstance(required,list) or not all(isinstance(x,str) and x for x in required):
            raise AuthorizationError('project has no externally configured mandatory quality command')
        if argv is not None and argv!=required:
            raise AuthorizationError('gate command differs from operator-managed policy')
        argv=required
        if not argv or any(not isinstance(x,str) or not x for x in argv):raise ProjectError('invalid gate argv')
        workdir=Path(item['worktree'])
        try:
            proc=subprocess.run(argv,cwd=workdir,capture_output=True,text=True,timeout=timeout,check=False,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
            result={'execution_id':eid,'candidate_digest':item['candidate_digest'],'artifact_digest':item['artifact_digest'],
                    'command':argv,'return_code':proc.returncode,'stdout_tail':proc.stdout[-5000:],
                    'stderr_tail':proc.stderr[-3000:],'status':'passed' if proc.returncode==0 else 'failed'}
        except subprocess.TimeoutExpired:
            result={'execution_id':eid,'candidate_digest':item['candidate_digest'],'artifact_digest':item['artifact_digest'],
                    'command':argv,'return_code':124,'stdout_tail':'','stderr_tail':'timeout','status':'failed'}
        # Detect mutations made by the tests themselves (and races).
        if list(GitWorkspace.changed_paths(workdir))!=json.loads(item['changed_paths_json']) or artifact_digest(workdir,json.loads(item['changed_paths_json']))!=item['artifact_digest']:
            raise ProjectError('artifacts changed during quality verification')
        return self.store.record_gate(eid,result)

    def acceptance_subject(self,eid:str,integration_commit:str)->dict:
        item=self.candidate(eid)
        gate=self.store.latest_gate(eid)
        if not gate or gate['status']!='passed' or gate['candidate_digest']!=item['candidate_digest']:
            raise AuthorizationError('no passing quality gate for current candidate')
        policy=TrustStore(self.trust_file,project_root=self.project.root).data.get('quality_commands',{}).get(self.project.id)
        if policy!=json.loads(gate['report_json'])['command']:
            raise AuthorizationError('quality policy has changed since gate verification')
        # Integration commit must be in the current project history. All candidate
        # code paths must match the integrated commit, including deleted files.
        git(self.project.root,'cat-file','-e',f'{integration_commit}^{{commit}}')
        current_head=git(self.project.root,'rev-parse','HEAD')
        proc=subprocess.run(['git','-C',str(self.project.root),'merge-base','--is-ancestor',integration_commit,current_head])
        if proc.returncode:raise AuthorizationError('integration commit is not reachable from project HEAD')
        workdir=Path(item['worktree'])
        paths=json.loads(item['changed_paths_json'])
        for rel in paths:
            wanted=workdir/rel
            proc=subprocess.run(['git','-C',str(self.project.root),'show',f'{integration_commit}:{rel}'],capture_output=True)
            if wanted.exists():
                if proc.returncode or hashlib.sha256(proc.stdout).digest()!=hashlib.sha256(wanted.read_bytes()).digest():
                    raise AuthorizationError(f'integration commit differs from reviewed code: {rel}')
            elif proc.returncode==0:
                raise AuthorizationError(f'deletion not integrated: {rel}')
            # A later commit must not undo the reviewed integration.
            now=subprocess.run(['git','-C',str(self.project.root),'show',f'HEAD:{rel}'],capture_output=True)
            if wanted.exists():
                if now.returncode or hashlib.sha256(now.stdout).digest()!=hashlib.sha256(wanted.read_bytes()).digest():
                    raise AuthorizationError(f'current HEAD no longer contains reviewed code: {rel}')
            elif now.returncode==0:
                raise AuthorizationError(f'current HEAD restored deleted code: {rel}')
        # Subject binds exact reviewed attempt and gate decision.
        result={'schema_version':'p2','project_id':self.project.id,'execution_id':eid,
                'task_id':self.store.get(eid)['task_id'],'attempt_id':item['attempt_id'],
                'definition_digest':self.store.get(eid)['definition_digest'],
                'candidate_digest':item['candidate_digest'],'artifact_digest':item['artifact_digest'],
                'gate_digest':gate['gate_digest'],'integration_commit':integration_commit}
        validate_p2(result,'acceptance-subject')
        return result

    def accept(self,eid:str,integration_commit:str,signature_file:str|Path,*,idem:str|None=None)->dict:
        subject=self.acceptance_subject(eid,integration_commit)
        proof=json.loads(Path(signature_file).read_text(encoding='utf-8'))
        key=TrustStore(self.trust_file,project_root=self.project.root).verify(subject,proof,project_id=self.project.id,operation='accept_task')
        task=self.project.validate_tasks()[self.store.get(eid)['task_id']]
        approval=ApprovalVerifier(self.project,self.trust_file).verify_task(task)
        if key in approval.get('approver_keys',[]):
            raise AuthorizationError('reviewer must be independent of requirement/task approvers')
        record=self.store.get(eid)
        return self.store.complete(eid,record['version'],subject,proof,self.trust_file,idem or f'accept:{eid}:{digest(subject)}')
