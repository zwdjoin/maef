"""Coordinator owns engineering state, delegates specialist execution and never codes.

P1 deliberate gate: discovery/spikes only until trusted delivery approval attestations
are available. FakeRunner is for offline demonstration, never substitutes approval.
"""
from __future__ import annotations
import datetime
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .contracts import digest,validate
from .project import Project, ProjectError
from .runners import FakeRunner,CodexCLIRunner,GitWorkspace,RunOutput,RunnerFailure,assert_changed_paths
from .store import Store,Conflict
from .governance import ApprovalVerifier, external_trust_path
from .quality import artifact_digest


def iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')


ROLES = {'analysis':'requirement_analyst','spike':'architect',
         'design':'architect','development':'developer','test':'tester',
         'integration':'developer','bugfix':'developer','review':'quality_reviewer'}


class Coordinator:
    def __init__(self,project:Project, *,runner=None,db_path=None,trust_file=None):
        self.project=project
        self.store=Store(db_path or project.runtime/'maef.sqlite3',project.id)
        self.runner=runner or FakeRunner()
        self.workspaces=GitWorkspace(project)
        self.trust_file=external_trust_path(trust_file)
        self.approval=ApprovalVerifier(project,self.trust_file) if self.trust_file else None

    def close(self):self.store.close()

    def _delivery_ready(self,task):
        if task['definition']['kind'] in ('analysis','spike'):
            return {'discovery':True}
        if self.approval is None:
            raise ProjectError('delivery needs external Ed25519 trust store')
        self.project.assert_source(task)
        return self.approval.verify_task(task)

    def sync(self) -> list[dict]:
        tasks=self.project.validate_tasks()
        results=[]
        for tid,task in tasks.items():
            results.append(self.store.register(tid,task['definition_digest']))
        return results

    def plan(self)->list[dict]:
        tasks=self.project.validate_tasks()
        states={rec['task_id']:rec for rec in self.store.all()}
        results=[]
        for tid,task in tasks.items():
            if tid not in states: continue
            rec=states[tid]
            if rec['definition_digest']!=task['definition_digest']:
                raise Conflict('task definition changed after registration')
            if rec['state']!='planned':continue
            if any(states.get(dep,{}).get('state')!='completed' for dep in task['definition']['depends_on']):
                continue
            try:self._delivery_ready(task)
            except ProjectError:continue
            result=self.store.transition(rec['execution_id'],rec['version'],'ready',
                          f'plan:{rec["execution_id"]}:{rec["version"]}',command='task.ready',allowed=('planned',))
            results.append(result)
        return results

    def _contract(self,task,entry,worktree_ref:str|None):
        kind=task['definition']['kind'];writable=kind not in ('analysis','spike','review')
        contract={
          'schema_version':'1.1','contract_id':f'ACT-{int(uuid.uuid4().int%900000)+100000}',
          'task_id':task['id'],'role':ROLES[kind],
          'framework_commit':self.project.lock['framework']['commit'],
          'project_commit':task['definition']['source_commit'],
          'requirement_refs':[r['ref'] for r in task['definition']['requirement_refs']],
          'objective':task['definition']['objective'],
          'scope':{'allowed_paths':[self.project.descriptor['paths']['source']+'/**',self.project.descriptor['paths']['tests']+'/**'] if writable else [],
                   'forbidden_paths':self.project.policy['execution']['protected_paths'] + ['.git/**','.multiagent/**'],
                   'non_goals':[]},
          'permissions':{'read':True,'write':writable,'network':False,
                         'git_push':False,'approve_requirement':False},
          'expected_outputs':task['definition']['expected_outputs'],
          'worktree_ref':worktree_ref,'deadline_hint':None,'issued_at':iso(),
          'project_id':self.project.id,'issued_by':{'kind':'service','principal_id':'coordinator'},
          'task_definition_digest':task['definition_digest'],
          'execution_id':entry['execution_id'],'attempt_id':entry['attempt_id'],
          'lease_epoch':entry['lease_epoch'],'baseline_id':task['definition']['baseline_id'],
          'required_runner_capabilities':['structured_result','sandboxed_workspace']}
        validate(contract,'agent-contract')
        return contract

    def schedule(self, *,max_tasks:int=1,lease_seconds:int=900)->list[dict]:
        if max_tasks<1:raise ValueError('max_tasks must be positive')
        tasks=self.project.validate_tasks()
        active=sum(r['state'] in ('leased','running') for r in self.store.all())
        limit=min(self.project.descriptor.get('max_parallel_agents',1),
                  self.project.policy['execution'].get('max_parallel_agents',1))
        capacity=max(0,min(max_tasks,limit-active))
        scheduled=[]
        for rec in self.store.all():
            if len(scheduled)>=capacity:break
            if rec['state']!='ready':continue
            task=tasks[rec['task_id']]
            self._delivery_ready(task)
            if not isinstance(self.runner,FakeRunner):
                self.project.assert_source(task)
            scheduled.append(self.store.claim(rec['execution_id'],rec['version'],
                'runner-worker',lease_seconds,f'claim:{rec["execution_id"]}:{rec["version"]}'))
        return scheduled

    def dispatch_once(self,*,timeout:int=600)->dict|None:
        item=self.store.claim_outbox()
        if not item:return None
        import json
        payload=json.loads(item['payload_json'])
        eid=payload['execution_id'];att=payload['attempt_id'];epoch=payload['lease_epoch']
        workdir=None
        try:
            row=self.store.get(eid)
            task=self.project.validate_tasks()[row['task_id']]
            if task['definition_digest']!=row['definition_digest']:
                raise Conflict('task definition digest mutated')
            self._delivery_ready(task)
            if isinstance(self.runner,FakeRunner):
                workdir=self.project.root
            else:
                self.project.assert_source(task)
                workdir=self.workspaces.create(att,task['definition']['source_commit'])
            contract=self._contract(task,payload,str(workdir))
            # Version 1: after claim, lease state version persisted in row.
            started=self.store.started(eid,att,epoch,row['version'],f'start:{att}')
            # A bounded CLI execution may outlast the initial queue lease.
            # Extend before launch, including timeout/grace; failure remains fenced.
            self.store.heartbeat(eid,att,epoch,max(120,timeout+90))
            output=self.runner.run(contract,workdir,timeout=timeout)
            if not isinstance(output,RunOutput):raise RunnerFailure('runner returned invalid envelope')
            if not isinstance(self.runner,FakeRunner):
                if not contract['permissions']['write'] and output.modified_paths:
                    raise RunnerFailure('read-only task unexpectedly modified tracked files')
                assert_changed_paths(output.modified_paths,contract['scope']['allowed_paths'],contract['scope']['forbidden_paths'])
            value={**output.content,'schema_version':'1.1',
                   'contract_id':contract['contract_id'],'task_id':task['id'],
                   'produced_at':iso(),'project_id':self.project.id,
                   'attempt_id':att,'lease_epoch':epoch,'contract_digest':digest(contract)}
            validate(value,'agent-result')
            # Independently inspect workspace artifacts; NEVER trust model path list.
            changed=() if isinstance(self.runner,FakeRunner) else GitWorkspace.changed_paths(workdir)
            if not isinstance(self.runner,FakeRunner):
                assert_changed_paths(changed,contract['scope']['allowed_paths'],contract['scope']['forbidden_paths'])
            candidate={'runner_type':'fake' if isinstance(self.runner,FakeRunner) else 'codex_or_adapter',
                       'worktree':str(workdir),'changed_paths':list(changed),
                       'artifact_digest':artifact_digest(workdir,changed),
                       'result_digest':digest(value),'attempt_id':att}
            # Model 'completed' is only a review candidate.
            accepted=self.store.finish(eid,att,epoch,started['version'],f'finish:{att}',value,
                    success=value['outcome']=='completed',candidate=candidate if value['outcome']=='completed' else None)
            self.store.mark_outbox(item['operation_id'],'completed',output.external_ref)
            return {'attempt_id':att,'task_id':task['id'],'state':accepted['state'],
                    'worktree':str(workdir),'result':value}
        except Exception as exc:
            # Runner may have produced external side effects. NEVER auto-replay.
            self.store.mark_outbox(item['operation_id'],'needs_reconciliation',str(exc)[:500])
            # Mark affected execution ambiguous with a separate, auditable event.
            self.store.mark_ambiguous(eid,att,epoch,repr(exc))
            return {'attempt_id':att,'state':'needs_reconciliation','error':str(exc),
                    'worktree':str(workdir) if workdir else None}


    def dispatch_batch(self, max_workers: int = 1, *, timeout: int = 600) -> list[dict]:
        """Each worker owns its own SQLite connection; only outbox claims are serialized.

        This is not a background service. Caller drives one bounded batch explicitly.
        """
        if max_workers < 1 or max_workers > 32:
            raise ValueError('max_workers must be between 1 and 32')
        cap=min(self.project.descriptor.get('max_parallel_agents',1),
                self.project.policy['execution'].get('max_parallel_agents',1))
        workers=min(max_workers,cap)
        def worker(_):
            own=Coordinator(self.project,runner=self.runner,db_path=self.store.path,trust_file=self.trust_file)
            try:return own.dispatch_once(timeout=timeout)
            finally:own.close()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return [r for r in pool.map(worker,range(workers)) if r is not None]
