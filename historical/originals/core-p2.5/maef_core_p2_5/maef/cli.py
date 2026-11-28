"""MAEF P2.5 CLI. Project-local governed execution and session bridge."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .project import load_project,ProjectError
from .runners import CodexCLIRunner,FakeRunner
from .coordinator import Coordinator
from .governance import ApprovalVerifier,external_trust_path,AuthorizationError
from .quality import QualityGate
from .store import Store,Conflict
from .session_bridge import SessionBridge, export_status


def main(argv=None):
    p=argparse.ArgumentParser(prog='maef',description='MAEF Core P2.5 (v1.1 contracts)')
    p.add_argument('--project',default='.',help='project repo root')
    p.add_argument('--trust-store',default=None,help='operator-managed JSON trust store OUTSIDE project')
    sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('doctor','sync','plan','status','events','recover','outbox','migrate'):
        a=sub.add_parser(cmd)
        if cmd=='events':a.add_argument('execution_id')
    a=sub.add_parser('schedule');a.add_argument('--max',type=int,default=1)
    for cmd in ('dispatch','tick'):
        a=sub.add_parser(cmd);a.add_argument('--runner',choices=['fake','codex'],default='fake')
        a.add_argument('--timeout',type=int,default=600);a.add_argument('--model',default=None)
        if cmd=='tick':a.add_argument('--max',type=int,default=1)
    sub.add_parser('probe-codex')
    a=sub.add_parser('verify-approval');a.add_argument('task_id')
    a=sub.add_parser('acceptance-receipt');a.add_argument('execution_id')
    a=sub.add_parser('gate');a.add_argument('execution_id');a.add_argument('--timeout',type=int,default=120)
    a=sub.add_parser('acceptance-subject');a.add_argument('execution_id');a.add_argument('--integration-commit',required=True)
    a=sub.add_parser('accept');a.add_argument('execution_id');a.add_argument('--integration-commit',required=True);a.add_argument('--signature',required=True)
    sub.add_parser('bridge-init',help='explicitly enable session bridge and backfill task events')
    sub.add_parser('bridge-status',help='project-wide snapshot')
    a=sub.add_parser('feed',help='global incremental project event stream')
    a.add_argument('--after',type=int,default=0);a.add_argument('--limit',type=int,default=50)
    a=sub.add_parser('export-status',help='write a Git-shareable derived status view')
    a.add_argument('--dest',default='.maef/handoff/STATUS.md')
    a=sub.add_parser('session',help='project-local cross-session collaboration')
    ses=a.add_subparsers(dest='session_command',required=True)
    a=ses.add_parser('start');a.add_argument('--client',required=True,choices=['codex-cli','chatgpt','human','agent','ci','other'])
    a.add_argument('--actor',required=True);a.add_argument('--role',default='observer');a.add_argument('--task-id')
    a=ses.add_parser('list');a.add_argument('--stale-after',type=int,default=600)
    for name in ('heartbeat','close','handoff','inbox','ack'):
        a=ses.add_parser(name);a.add_argument('session_id')
        if name=='inbox':a.add_argument('--after',type=int);a.add_argument('--limit',type=int,default=50)
        if name=='handoff':a.add_argument('--after',type=int)
        if name=='ack':a.add_argument('sequence',type=int)
    a=ses.add_parser('send');a.add_argument('sender');a.add_argument('--type',dest='message_type',required=True)
    a.add_argument('--title',required=True);a.add_argument('--body',required=True)
    a.add_argument('--target');a.add_argument('--idem-key',required=True)
    args=p.parse_args(argv)
    try:
        if args.command=='probe-codex':
            print(json.dumps(CodexCLIRunner().probe(),ensure_ascii=False,indent=2));return 0
        project=load_project(args.project)
        trust=external_trust_path(args.trust_store)
        if args.command=='doctor':
            print(json.dumps({'project_id':project.id,'schema_version':'1.1',
                'task_count':len(project.validate_tasks()),'framework_pin_match':True,
                'approval_attestation':'external trust available' if trust else 'UNAVAILABLE; delivery blocked',
                'framework_manifest':'DEVELOPMENT FIXTURE; NOT A TRUSTED BUILD ATTESTATION'},ensure_ascii=False,indent=2))
            return 0
        if args.command=='migrate':
            print(json.dumps({'backup':Store.migrate(project.runtime/'maef.sqlite3',project.id)}));return 0
        if args.command=='verify-approval':
            tasks=project.validate_tasks();task=tasks[args.task_id]
            if not trust:raise AuthorizationError('external trust-store required')
            value=ApprovalVerifier(project,trust).verify_task(task)
            print(json.dumps(value,indent=2,ensure_ascii=False));return 0
        if args.command in ('bridge-init','bridge-status','feed','export-status','session'):
            store=Store(project.runtime/'maef.sqlite3',project.id)
            try:
                if args.command=='bridge-init':value=SessionBridge.initialize(store)
                else:
                    bridge=SessionBridge(store)
                    if args.command=='bridge-status':value=bridge.snapshot()
                    elif args.command=='feed':value=bridge.feed(after=args.after,limit=args.limit)
                    elif args.command=='export-status':value=export_status(project,bridge,dest=args.dest)
                    elif args.command=='session':
                        sc=args.session_command
                        if sc=='start':value=bridge.start(client=args.client,actor=args.actor,role=args.role,task_id=args.task_id)
                        elif sc=='list':value=bridge.sessions(stale_after=args.stale_after)
                        elif sc=='heartbeat':value=bridge.heartbeat(args.session_id)
                        elif sc=='close':value=bridge.close(args.session_id)
                        elif sc=='handoff':value=bridge.handoff(args.session_id,after=args.after)
                        elif sc=='inbox':value=bridge.inbox(args.session_id,after=args.after,limit=args.limit)
                        elif sc=='ack':value=bridge.ack(args.session_id,args.sequence)
                        elif sc=='send':value=bridge.send(args.sender,message_type=args.message_type,
                                title=args.title,body=args.body,target=args.target,idem_key=args.idem_key)
                        else:raise ValueError('unknown session subcommand')
                    else:raise ValueError('unknown bridge subcommand')
                print(json.dumps(value,ensure_ascii=False,indent=2,default=str));return 0
            finally:store.close()
        runner=CodexCLIRunner(model=args.model) if getattr(args,'runner',None)=='codex' else FakeRunner()
        if isinstance(runner,CodexCLIRunner):runner.probe()
        coord=Coordinator(project,runner=runner,trust_file=trust)
        try:
            cmd=args.command
            if cmd=='sync':value=coord.sync()
            elif cmd=='plan':value=coord.plan()
            elif cmd=='status':value=coord.store.all()
            elif cmd=='outbox':value=coord.store.outbox()
            elif cmd=='events':value=coord.store.events_for(args.execution_id)
            elif cmd=='recover':value={'marked_unknown':coord.store.reconcile_unknown(),
                   'message':'manual investigation required; no automatic retry'}
            elif cmd=='schedule':value=coord.schedule(max_tasks=args.max)
            elif cmd=='dispatch':value=coord.dispatch_once(timeout=args.timeout)
            elif cmd=='tick':
                registered=coord.sync();planned=coord.plan()
                scheduled=coord.schedule(max_tasks=args.max,lease_seconds=max(900,args.timeout+90))
                results=coord.dispatch_batch(max_workers=args.max,timeout=args.timeout)
                value={'registered':registered,'planned':planned,'scheduled':scheduled,
                       'dispatched':results[0] if args.max==1 else results}
            elif cmd=='acceptance-receipt':value=coord.store.acceptance(args.execution_id)
            elif cmd=='gate':
                value=QualityGate(project,coord.store,trust).run(args.execution_id,timeout=args.timeout)
            elif cmd=='acceptance-subject':
                value=QualityGate(project,coord.store,trust).acceptance_subject(args.execution_id,args.integration_commit)
            elif cmd=='accept':
                value=QualityGate(project,coord.store,trust).accept(args.execution_id,args.integration_commit,args.signature)
            else:raise ValueError('unknown subcommand')
            print(json.dumps(value,indent=2,ensure_ascii=False,default=str))
            return 0
        finally:coord.close()
    except (ProjectError,ValueError,RuntimeError,KeyError,OSError,Conflict) as exc:
        print(f'MAEF ERROR: {exc}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
