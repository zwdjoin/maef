"""Review-only probes. Run with the selected isolated framework interpreter."""
import json,sys,tempfile
from pathlib import Path

mode=sys.argv[1]
with tempfile.TemporaryDirectory(prefix='hist001-probe-') as tmp:
    root=Path(tmp)
    if mode=='current':
        import subprocess
        from maef import projects,tasks,knowledge
        from maef.storage import Store
        subprocess.run(['git','init','-q',str(root)],check=True)
        projects.initialize(str(root),'probe')
        s=Store(root)
        try:
            tasks.create(s,'T-1','probe');tasks.transition(s,'T-1','READY',0,'probe')
            token=tasks.lease(s,'T-1','probe',60)['fencing_token'];tasks.start(s,'T-1',token)
            result=tasks.transition(s,'T-1','VERIFYING',3,'without token')
            print('C-01: generic transition without token =>',result['status'])
            s.con.execute('UPDATE leases SET expires_at=0')
            try:tasks.recover(s,'T-1','expired verifying')
            except Exception as e:print('C-02: VERIFYING recovery rejected:',type(e).__name__,str(e))
            path=root/'knowledge/inbox/ORPHAN.md';path.write_text('synthetic unindexed evidence')
            print('C-03: reconcile with unindexed inbox file =>',json.dumps(knowledge.reconcile(s,root)))
        finally:s.close()
    elif mode=='historical':
        from maef.store import Store
        from maef.session_bridge import SessionBridge
        s=Store(root/'runtime/maef.sqlite3','probe')
        try:
            s.register('TASK-001','sha256:'+'a'*64)
            result=s.transition('RUN-001',1,'completed','probe-bypass',command='task.ready',allowed=('planned',))
            print('H-01: generic Store.transition planned->completed without signature/gate =>',result)
            print('H-01 acceptance proof =>',s.acceptance('RUN-001'))
            SessionBridge.initialize(s);b=SessionBridge(s)
            session=b.start(client='human',actor='claimed-human',role='reviewer')
            print('H-02: arbitrary actor label accepted (metadata only) =>',session['actor'])
            print('SQLite integrity =>',s.db.execute('PRAGMA integrity_check').fetchone()[0])
        finally:s.close()
