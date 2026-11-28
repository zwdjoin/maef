from __future__ import annotations
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from maef.project import load_project,ProjectError
from maef.coordinator import Coordinator
from maef.runners import FakeRunner
from maef.store import Store,Conflict
from maef.session_bridge import SessionBridge,export_status,render_status
from maef.mcp_server import BridgeMCP


def store_and_bridge(root):
    p=load_project(root)
    store=Store(p.runtime/'maef.sqlite3',p.id)
    SessionBridge.initialize(store)
    return p,store,SessionBridge(store)


def test_backfill_p2_task_events(project_root):
    p=load_project(project_root)
    c=Coordinator(p,runner=FakeRunner());c.sync();c.plan()
    before=c.store.events_for('RUN-016')
    assert len(before)>=2
    SessionBridge.initialize(c.store)
    b=SessionBridge(c.store)
    seq=b.feed()['events']
    assert [x['payload']['event_id'] for x in seq]==[x['event_id'] for x in before]
    c.schedule();new=b.feed(after=seq[-1]['seq'])['events']
    assert new and new[0]['kind']=='execution_event'
    assert b.snapshot()['task_states']['leased']==1
    c.close()


def test_idempotent_initialize(project_root):
    p,s,b=store_and_bridge(project_root)
    a=SessionBridge.initialize(s)
    assert a['bridge_version']=='p2.5'
    assert b.feed()['events']==[]
    s.close()


def test_sessions_messaging_ack_resume(project_root):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='codex-cli',actor='worker',role='developer')
    c=b.start(client='chatgpt',actor='planner',role='observer')
    report=b.send(a['session_id'],message_type='progress',title='Tests passed',body='18 tests',idem_key='report-1',target=c['session_id'])
    assert b.send(a['session_id'],message_type='progress',title='Tests passed',body='18 tests',idem_key='report-1',target=c['session_id'])['replayed']
    with pytest.raises(Conflict):b.send(a['session_id'],message_type='progress',title='Changed',body='18 tests',idem_key='report-1',target=c['session_id'])
    assert b.inbox(c['session_id'])['messages'][0]['seq']==report['seq']
    assert b.inbox(a['session_id'])['messages']==[]
    assert b.ack(c['session_id'],report['seq'])['ack_cursor']==report['seq']
    assert b.inbox(c['session_id'])['messages']==[]
    s.close()
    s2=Store(p.runtime/'maef.sqlite3',p.id);b2=SessionBridge(s2)
    assert b2.inbox(c['session_id'])['messages']==[]
    with pytest.raises(ValueError):b2.ack(c['session_id'],10000)
    s2.close()


def test_broadcast_and_unknown_target(project_root):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='human',actor='a')['session_id'];c=b.start(client='human',actor='b')['session_id']
    b.send(a,message_type='question',title='Choice?',body='Should we ship?',idem_key='q1')
    assert len(b.inbox(c)['messages'])==1
    with pytest.raises(KeyError):b.send(a,message_type='note',title='secret',body='x',idem_key='x',target='SES-not-a-session')
    assert b.snapshot()['open_items'][0]['title']=='Choice?'
    s.close()


def test_closed_session_cannot_send(project_root):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='human',actor='a')['session_id'];b.close(a)
    with pytest.raises(Conflict):b.send(a,message_type='note',title='hello',body='world',idem_key='1')
    assert b.close(a)['status']=='closed'
    assert b.sessions()[0]['presence']=='closed'
    s.close()


def test_concurrent_senders_monotonic_feed(project_root):
    p,s,b=store_and_bridge(project_root)
    senders=[b.start(client='agent',actor=str(i))['session_id'] for i in range(4)]
    s.close()
    def send(i):
        local=Store(p.runtime/'maef.sqlite3',p.id)
        try:
            bridge=SessionBridge(local)
            return bridge.send(senders[i%4],message_type='progress',title=f't-{i}',body='ok',idem_key=f'i-{i}')
        finally:local.close()
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(send,range(24)))
    assert len({r['seq'] for r in rows})==24
    s=Store(p.runtime/'maef.sqlite3',p.id);b=SessionBridge(s)
    seqs=[r['seq'] for r in b.feed(limit=200)['events']]
    assert seqs==sorted(seqs) and len(seqs)==28
    s.close()


def test_mcp_no_governance_mutations(project_root):
    p,s,b=store_and_bridge(project_root)
    session=b.start(client='codex-cli',actor='worker')['session_id']
    bridge=BridgeMCP(b,session)
    tools=bridge.handle({'jsonrpc':'2.0','id':1,'method':'tools/list'})['result']['tools']
    assert 'session_send' in [t['name'] for t in tools]
    assert 'accept_task' not in [t['name'] for t in tools]
    denied=bridge.handle({'jsonrpc':'2.0','id':2,'method':'tools/call',
         'params':{'name':'task_complete','arguments':{}}})
    assert denied['error']['code']==-32602
    ok=bridge.handle({'jsonrpc':'2.0','id':3,'method':'tools/call','params':{
        'name':'session_send','arguments':{'message_type':'note','title':'Note','body':'Hello','idem_key':'mcp-1'}}})
    assert ok['result']['structuredContent']['replayed'] is False
    ro=BridgeMCP(b,None)
    assert [t['name'] for t in ro.handle({'id':1,'method':'tools/list'})['result']['tools']]==['project_status','project_events']
    s.close()


def test_mcp_stdio_roundtrip(project_root):
    p,s,b=store_and_bridge(project_root)
    ses=b.start(client='codex-cli',actor='worker')['session_id'];s.close()
    indata='\n'.join(json.dumps(x) for x in [
      {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-03-26'}},
      {'jsonrpc':'2.0','method':'notifications/initialized'},
      {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'session_handoff','arguments':{}}}
    ])+'\n'
    run=subprocess.run([sys.executable,'-m','maef.mcp_server','--project',str(project_root),'--session-id',ses],
        input=indata,text=True,capture_output=True,timeout=12)
    assert run.returncode==0,run.stderr
    outs=[json.loads(x) for x in run.stdout.splitlines()]
    assert [x['id'] for x in outs]==[1,2]
    assert outs[1]['result']['structuredContent']['project_id']=='p1-project'


def test_export_does_not_leak_body(project_root):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='human',actor='owner')['session_id']
    b.send(a,message_type='blocker',title='Need approval',body='VERY-SENSITIVE-SECRET',idem_key='1')
    path=export_status(p,b)['path']
    rendered=Path(path).read_text()
    assert 'Need approval' in rendered
    assert 'VERY-SENSITIVE-SECRET' not in rendered
    assert 'not an approval' in rendered.lower()
    with pytest.raises(ProjectError):export_status(p,b,dest='requirements/revisions/REQ-001.yaml')
    s.close()


def test_bridge_not_shared_between_projects(project_root,tmp_path):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='human',actor='one')['session_id']
    other=Store(tmp_path/'other.sqlite3','other-project')
    SessionBridge.initialize(other)
    second=SessionBridge(other)
    assert second.sessions()==[]
    assert second.feed()['events']==[]
    with pytest.raises(KeyError):second.inbox(a)
    other.close();s.close()


def test_cli_bridge_commands(project_root):
    root=Path(__file__).resolve().parents[1]
    def cli(*args):
        x=subprocess.run([sys.executable,'-m','maef','--project',str(project_root),*args],
                         cwd=root,capture_output=True,text=True,timeout=15)
        assert x.returncode==0,x.stderr
        return json.loads(x.stdout)
    assert cli('bridge-init')['bridge_version']=='p2.5'
    a=cli('session','start','--client','codex-cli','--actor','codex','--role','developer')
    b=cli('session','start','--client','human','--actor','user')
    cli('session','send',a['session_id'],'--type','progress','--title','Done',
        '--body','Task finished','--target',b['session_id'],'--idem-key','1')
    assert cli('session','inbox',b['session_id'])['messages'][0]['title']=='Done'
    assert cli('feed')['events']
    assert cli('bridge-status')['project_id']=='p1-project'
    assert Path(cli('export-status')['path']).exists()


def test_mcp_rejects_closed_session(project_root):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='agent',actor='x')['session_id'];b.close(a)
    with pytest.raises(Conflict):BridgeMCP(b,a)
    s.close()


def test_public_p25_schemas(project_root):
    from jsonschema import Draft202012Validator
    from importlib import resources
    p,s,b=store_and_bridge(project_root)
    session=b.start(client='codex-cli',actor='dev')
    for kind, obj in [('session',session),('message',{
        'message_type':'progress','title':'Done','body':'OK','idem_key':'run-1'}),
         ('feed',b.feed())]:
        path=Path(__file__).resolve().parents[1]/'maef'/'schemas'/'p2.5'/f'{kind}.schema.json'
        schema=json.loads(path.read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(obj)
    s.close()


def test_global_feed_redacts_private_messages(project_root):
    p,s,b=store_and_bridge(project_root)
    a=b.start(client='human',actor='alice')['session_id']
    c=b.start(client='human',actor='carol')['session_id']
    e=b.start(client='human',actor='eve')['session_id']
    seq=b.send(a,message_type='note',title='Private title',body='PRIVATE-PAYLOAD',idem_key='m1',target=c)['seq']
    raw=b.db.execute('SELECT payload_json FROM bridge_feed WHERE seq=?',(seq,)).fetchone()[0]
    assert 'PRIVATE-PAYLOAD' in raw  # durable source stays intact
    events=b.feed(after=seq-1)['events']
    assert 'body' not in events[0]['payload'] and 'title' not in events[0]['payload']
    other=b.feed(after=seq-1,viewer_session=e)['events']
    assert 'body' not in other[0]['payload']
    mine=b.feed(after=seq-1,viewer_session=c)['events']
    assert mine[0]['payload']['body']=='PRIVATE-PAYLOAD'
    s.close()


def test_status_symlink_cannot_overwrite_project_file(project_root):
    p,s,b=store_and_bridge(project_root)
    origin=project_root/'requirements/modules.yaml'
    original=origin.read_bytes()
    handoff=project_root/'.maef/handoff'
    handoff.mkdir(parents=True,exist_ok=True)
    (handoff/'STATUS.md').symlink_to(origin)
    with pytest.raises(ProjectError):export_status(p,b)
    assert origin.read_bytes()==original
    s.close()


def test_execution_feed_rollback_is_atomic(project_root):
    p,s,b=store_and_bridge(project_root)
    from maef.store import timestamp
    import uuid
    before=b.feed()['next_cursor']
    # Direct SQL insertion is only used for rollback verification.
    with pytest.raises(RuntimeError):
        with s.tx():
            ev='EVT-'+uuid.uuid4().hex
            s.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?)',(
                ev,p.id,'RUN-test-rollback',1,'test.rollback','{}','{"marker":"rolled-back"}',timestamp()))
            assert b.feed(after=before)['events']
            raise RuntimeError('force transaction rollback')
    assert b.feed(after=before)['events']==[]
    s.close()
